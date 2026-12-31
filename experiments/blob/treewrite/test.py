"""Exercise loose tree publication in a fresh repository with no inherited Git paths."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zlib

git = "/git/git"
writer = Path("write.py").resolve()
blob_writer = writer.parent.parent / "loosewrite" / "write.py"
reader = writer.parent.parent / "looseread" / "read.py"
for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]


def call(*args, data=b"", status=0):
    proc = subprocess.run(args, input=data, capture_output=True, timeout=60)
    assert proc.returncode == status, (args, proc.returncode, proc.stderr[:200])
    if status:
        assert not proc.stdout
    return proc.stdout


def path(oid):
    text = oid.decode()
    return root / text[:2] / text[2:]


def record(name, oid, mode=b"100644"):
    return mode + b" " + name + b"\0" + bytes.fromhex(oid.decode())


def check(body):
    oid = call(git, "hash-object", "-t", "tree", "--stdin", data=body).strip()
    assert not path(oid).exists()
    assert call(sys.executable, writer, root, data=body) == oid + b"\n"
    assert call(git, "cat-file", "tree", oid) == body
    assert call(sys.executable, reader, root, "tree", oid) == body
    listing = call(git, "ls-tree", "-z", oid)
    assert call(git, "mktree", "-z", data=listing).strip() == oid
    return oid


def snapshot(file):
    return file.stat().st_ino, file.stat().st_mtime_ns, file.read_bytes()


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    call(git, "init", "-q", "--object-format=sha1")
    root = Path(".git/objects")
    a, b = [call(sys.executable, blob_writer, root, data=s).strip()
            for s in (b"one\n", b"two\0\xff")]
    empty = check(b"")
    child = check(record(b"file", b))
    body = record(b"a.c", a) + record(b"a", child, b"40000") + record(b"z", a)
    parent = check(body)
    recursive = call(git, "ls-tree", "-rz", parent)
    assert recursive == b"".join(b"100644 blob " + oid + b"\t" + name + b"\0"
                                 for name, oid in [(b"a.c", a), (b"a/file", b), (b"z", a)])
    for line in recursive.rstrip(b"\0").split(b"\0"):
        prefix, name = line.split(b"\t")
        print("  %s  %s" % (prefix[-40:-28].decode(), name.decode()))
    check(record(b"\xff\t\n", a))
    large = b"".join(record(b"%04d" % i, a) for i in range(311))
    large += record(b"0311" + b"x"*15, a)
    assert len(large) == 9999
    check(large)
    print("PASS five trees match Git IDs, listings and raw bodies through 9999 bytes")

    theirs = call(git, "mktree", data=b"100644 blob " + a + b"\tgit\n").strip()
    saved = snapshot(path(theirs))
    assert call(sys.executable, writer, root, data=record(b"git", a)).strip() == theirs
    assert saved == snapshot(path(theirs))
    print("PASS Git-created tree reused in place")

    file_a = record(b"a", a)
    directory_a = record(b"a", empty, b"40000")
    invalid = [body[:-1], b"?", file_a + file_a, file_a + record(b"a.c", a) + directory_a,
               directory_a + record(b"a.c", a), record(b"z", a) + file_a,
               record(b"a/b", a), record(b"", a), record(b"x"*256, a),
               record(b"exec", a, b"100755"), large[:7] + b"0" + large[7:]]
    before = set(root.rglob("*"))
    for bad in invalid:
        call(sys.executable, writer, root, data=bad, status=2)
    assert before == set(root.rglob("*"))
    print("PASS 11 rejected bodies including distant duplicate and directory inversion")
    call(git, "mktree", data=b"100755 blob " + a + b"\texec\n")
    print("PASS Git accepts executable mode outside this profile")

    target = path(parent)
    target.unlink()
    target.write_bytes(zlib.compress(b"tree %d\0" % len(body) + body[:-1] + bytes([body[-1] ^ 1])))
    saved = snapshot(target)
    call(sys.executable, writer, root, data=body, status=2)
    assert snapshot(target) == saved and not list(root.rglob("tmp_blob_*"))
    print("PASS conflicting same-length tree preserved, no temp files left")
