"""Never use the developer's object store. Git writes only into this temp repo."""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import zlib

git = "/git/git"
writer = Path("write.py").resolve()
reader = writer.parent.parent / "looseread" / "read.py"
exe = writer.with_name("candidate")
for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]


def call(*args, data=b"", status=0):
    proc = subprocess.run(args, input=data, capture_output=True, timeout=30)
    assert proc.returncode == status, (args, proc.returncode, proc.stderr[:200])
    if status:
        assert not proc.stdout
    return proc.stdout


def write(body, status=0):
    return call(sys.executable, writer, root, data=body, status=status)


def digest(body):
    return call(git, "hash-object", "--stdin", data=body)


def path(oid):
    text = oid.strip().decode()
    return root / text[:2] / text[2:]


def snapshot(file):
    info = file.stat()
    return info.st_ino, info.st_mtime_ns, file.read_bytes()


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    call(git, "init", "-q", "--object-format=sha1")
    root = Path(".git/objects")
    rng = random.Random(12)
    bodies = [b"abc", bytes(range(256))]
    bodies += [rng.randbytes(n) for n in (0, 1, 9, 10, 99, 100, 999, 1000, 9998, 9999)]
    for body in bodies:
        oid = digest(body)
        assert not path(oid).exists()
        assert write(body) == oid
        assert call(git, "cat-file", "blob", oid.strip()) == body
        assert call(sys.executable, reader, root, "blob", oid.strip()) == body
        saved = snapshot(path(oid))
        assert write(body) == oid
        assert snapshot(path(oid)) == saved
    print("PASS 12 matching Git IDs, Git and loose reader recover every body")
    print("PASS 12 retries preserve inode, mtime and compressed bytes")
    print("  9999 bytes ->", oid.decode().strip())
    for body in (b"Git first", rng.randbytes(8192)):
        oid = call(git, "-c", "core.looseCompression=0", "hash-object", "-w", "--stdin", data=body)
        saved = snapshot(path(oid))
        assert write(body) == oid and snapshot(path(oid)) == saved
    print("PASS two Git-created blobs reused without recompression")
    body = b"race"*2000
    oid = digest(body)
    with ThreadPoolExecutor(max_workers=8) as pool:
        assert list(pool.map(write, [body]*8)) == [oid]*8
    assert call(git, "cat-file", "blob", oid.strip()) == body
    assert not list(root.rglob("tmp_blob_*"))
    print("PASS eight concurrent writers, one readable object, no temp names")
    before = set(root.rglob("*"))
    write(b"x"*10000, 2)
    assert set(root.rglob("*")) == before
    body = b"conflict"
    oid = digest(body)
    file = path(oid)
    file.parent.mkdir(exist_ok=True)
    raw = b"blob 8\0conflict"
    wrong = raw[:-1] + b"X"
    for data in (b"broken", zlib.compress(wrong), zlib.compress(raw)+b"x"):
        file.write_bytes(data)
        saved = snapshot(file)
        write(body, 2)
        assert snapshot(file) == saved
        file.unlink()
    print("PASS oversize rejected, three conflicting files preserved")
    target = Path(tmp) / "target"
    target.write_bytes(zlib.compress(raw))
    saved = snapshot(target)
    file.symlink_to(target)
    write(body, 2)
    assert file.is_symlink() and snapshot(target) == saved
    file.unlink()
    os.mkfifo(file)
    write(body, 2)
    file.unlink()
    moved = Path(tmp) / "moved"
    file.parent.rename(moved)
    file.parent.symlink_to(moved, target_is_directory=True)
    write(body, 2)
    assert not file.exists()
    assert not list(root.rglob("tmp_blob_*")) and not list(moved.glob("tmp_blob_*"))
    print("PASS symlinks and FIFO refused, no temp names left")
    packet = oid.strip() + len(body).to_bytes(2, "big") + body
    for wire in (b"", b"\1"+packet[:-1], b"\1"+packet.upper(), b"\2"+packet,
                 b"\2"+packet+wrong, b"\0"+b"x"*10000):
        call(exe, data=wire, status=2)
    print("PASS six direct kernel and protocol rejection cases")
