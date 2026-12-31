"""End-to-end comparisons and separate challenges to the kernel and its adapter."""
import hashlib
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import zlib

git = "/git/git"
reader = Path("read.py").resolve()
candidate = Path("candidate").resolve()


def ok(*args, data=b""):
    return subprocess.run(args, input=data, capture_output=True, check=True).stdout


def reject(*args, data=b""):
    proc = subprocess.run(args, input=data, capture_output=True, timeout=10)
    assert (proc.returncode, proc.stdout) == (2, b""), (args, proc.stderr[:100])


def compare(oid, kind):
    for mode in ("-t", kind):
        expected = ok(git, "cat-file", mode, oid)
        assert ok(sys.executable, reader, root, mode, oid) == expected
    return oid


def filename(oid):
    return root / oid[:2] / oid[2:]


def bad(oid, mode="-t"):
    reject(sys.executable, reader, root, mode, oid)


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    os.environ.update(GIT_AUTHOR_NAME="A", GIT_AUTHOR_EMAIL="a@example.org",
                      GIT_COMMITTER_NAME="C", GIT_COMMITTER_EMAIL="c@example.org",
                      GIT_AUTHOR_DATE="1117148400 +0000", GIT_COMMITTER_DATE="1117150200 +0000")
    ok(git, "init", "-q", "--object-format=sha1")
    root = Path(".git/objects")
    rng = random.Random(11)
    for n in (0, 1, 9, 10, 99, 100, 999, 1000, 9999):
        oid = ok(git, "hash-object", "-w", "--stdin", data=rng.randbytes(n)).strip().decode()
        compare(oid, "blob")
    empty = ok(git, "mktree").strip().decode()
    compare(empty, "tree")
    tree = ok(git, "mktree", data=b"100644 blob " + oid.encode() + b"\tfile\n").strip().decode()
    compare(tree, "tree")
    first = ok(git, "commit-tree", tree, data=b"root\n").strip().decode()
    compare(first, "commit")
    other = ok(git, "commit-tree", empty, "-p", first, data=b"next").strip().decode()
    compare(other, "commit")
    merge = ok(git, "commit-tree", tree, "-p", other, "-p", first, data=b"merge").strip().decode()
    compare(merge, "commit")
    for key in (merge, tree, oid):
        kind = ok(sys.executable, reader, root, "-t", key).strip().decode()
        body = ok(sys.executable, reader, root, kind, key)
        print("  %s  %-6s %d bytes" % (key[:12], kind, len(body)))
    print("PASS 28 Git cat-file comparisons for 14 loose objects")

    path = filename(oid)
    compressed = path.read_bytes()
    raw = zlib.decompress(compressed)
    name = path.relative_to(root).as_posix().encode()
    key = oid.encode()
    assert ok(candidate, data=b"\0" + key) == name
    wire = b"\1" + key + name + key + raw
    assert ok(candidate, data=wire) == b"\0" + raw.split(b"\0", 1)[1]
    for pos in (1, 41, 82):
        reject(candidate, data=wire[:pos] + bytes([wire[pos] ^ 1]) + wire[pos+1:])
    reject(candidate, data=b"\1" + key + name + key + b"blob 01\0a")
    print("PASS kernel rejects changed request, path, digest and bad frame")

    bad(oid, "tree")
    bad(oid.upper())
    bad("../" + oid)
    bad("0"*40)
    for invalid in (b"blob 01\0a", b"tag 1\0a", b"blob 10000\0" + b"x"*10000,
                    b"tree 1\0", b"commit 10000\0" + b"x"*10000):
        actual = hashlib.sha1(invalid).hexdigest()
        target = filename(actual)
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(zlib.compress(invalid))
        bad(actual)
    print("PASS lookup errors and five correctly named unsupported frames")

    changed = raw[:-1] + bytes([raw[-1] ^ 1])
    assert len(changed) == len(raw)
    path.write_bytes(zlib.compress(changed))
    bad(oid)
    print("PASS same-length body change rejected under the old ID")
    for broken in (b"", b"not zlib", compressed[:-1], compressed+b"junk",
                   compressed+compressed, zlib.compress(b"a"*1000000), b"x"*65537):
        path.write_bytes(broken)
        bad(oid)
    print("PASS seven compressed input failures including trailing data and overflow")
    path.unlink()
    alias = Path(tmp) / "copy"
    alias.write_bytes(compressed)
    path.symlink_to(alias)
    bad(oid)
    path.unlink()
    os.mkfifo(path)
    bad(oid)
    path.unlink()
    path.write_bytes(compressed)
    moved = Path(tmp) / "moved"
    path.parent.rename(moved)
    path.parent.symlink_to(moved, target_is_directory=True)
    bad(oid)
    print("PASS file symlink, FIFO and directory symlink rejected")
