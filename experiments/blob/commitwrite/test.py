"""Create a complete history without using Git to write its objects."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zlib

base = Path(__file__).resolve().parent.parent
git = "/git/git"
for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]
os.environ.update(GIT_EXEC_PATH="/git", GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="test@example.org",
                  GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="test@example.org",
                  GIT_AUTHOR_DATE="1117148400 +0000", GIT_COMMITTER_DATE="1117148400 +0000")


def call(*args, data=b"", status=0):
    proc = subprocess.run(args, input=data, capture_output=True, timeout=60)
    assert proc.returncode == status, (args, proc.returncode, proc.stderr[:240])
    if status:
        assert not proc.stdout
    return proc.stdout


def store(package, body, status=0):
    return call(sys.executable, base / package / "write.py", root, data=body, status=status).strip()


def path(oid):
    return root / oid[:2].decode() / oid[2:].decode()


def snapshot(file):
    return file.stat().st_ino, file.stat().st_mtime_ns, file.read_bytes()


def tree(content):
    blob = store("loosewrite", content)
    return store("treewrite", b"100644 file\0" + bytes.fromhex(blob.decode()))


def body(t, parents, msg):
    who = b"Test <test@example.org> 1117148400 +0000"
    lines = [b"tree " + t] + [b"parent " + p for p in parents]
    return b"\n".join(lines + [b"author " + who, b"committer " + who, b"", msg])


def commit(t, parents, msg):
    data = body(t, parents, msg)
    oid = call(git, "hash-object", "-t", "commit", "--stdin", data=data).strip()
    assert not path(oid).exists()
    assert store("commitwrite", data) == oid
    assert call(git, "cat-file", "commit", oid) == data
    assert call(sys.executable, base / "looseread/read.py", root, "commit", oid) == data
    assert call(git, "show", "-s", "--format=%P", oid).split() == parents
    return oid


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    call(git, "init", "-q", "--object-format=sha1")
    root = Path(".git/objects")
    head = Path(".git/HEAD").read_bytes()
    initial = commit(tree(b"initial\n"), [], b"root\n")
    left = commit(tree(b"left\n"), [initial], b"left\n")
    right = commit(tree(b"right\n"), [initial], b"right\n")
    merged = tree(b"left\nright\n")
    tip = commit(merged, [left, right], b"merge\n")
    assert set(call(git, "rev-list", tip).split()) == {initial, left, right, tip}
    assert len(call(git, "rev-list", "--objects", tip).splitlines()) == 12
    assert call(git, "show", tip + b":file") == b"left\nright\n"
    for line in call(git, "log", "--topo-order", "--format=%h %s", tip).splitlines():
        print("  " + line.decode())
    assert call(git, "fsck", "--strict", "--no-reflogs", tip) == b""
    print("PASS Git fsck --strict and rev-list on 12 reachable objects")
    print("PASS Git reads the merged file by commit ID and path")
    swapped = commit(merged, [right, left], b"merge\n")
    assert swapped != tip
    print("PASS reversed parents preserved and distinct from the first merge")
    header = body(merged, [tip], b"")
    long_msg = b"x" * (9999-len(header))
    commit(merged, [tip], long_msg)
    print("PASS six commit IDs and bodies including 9999 bytes without final LF")
    original = call(git, "commit-tree", merged, "-p", tip, data=b"Git first\n").strip()
    saved = snapshot(path(original))
    assert store("commitwrite", body(merged, [tip], b"Git first\n")) == original
    assert snapshot(path(original)) == saved
    print("PASS Git-created commit reused in place")

    invalid = [b"", header[:-1], header + long_msg + b"x", header + b"x\0",
               header.replace(merged, merged.upper()), header.replace(b"parent ", b"parents "),
               header.replace(b"author ", b"author \n"), header.replace(b"committer ", b""),
               body(merged, [initial, left, right], b"octopus"),
               header[:-1] + b"encoding UTF-8\n\n", header[:-1] + b"gpgsig test\n more\n\n"]
    before = set(root.rglob("*"))
    for data in invalid:
        store("commitwrite", data, 2)
    assert before == set(root.rglob("*"))
    call(git, "commit-tree", merged, "-p", initial, "-p", left, "-p", right, data=b"octopus")
    print("PASS 11 rejections, including three parents supported by Git")
    target = path(swapped)
    raw = zlib.decompress(target.read_bytes())
    target.unlink()
    target.write_bytes(zlib.compress(raw[:-1] + b"X"))
    saved = snapshot(target)
    store("commitwrite", body(merged, [right, left], b"merge\n"), 2)
    assert snapshot(target) == saved
    assert not list(root.rglob("tmp_blob_*"))
    assert Path(".git/HEAD").read_bytes() == head
    assert not Path(".git/index").exists() and not call(git, "for-each-ref")
    print("PASS conflict preserved, no refs or index written")
