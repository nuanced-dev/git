"""Use standard Git object validation and separately test arbitrary raw bytes."""
import hashlib
import os
import random
import subprocess
import tempfile
import zlib
from pathlib import Path

candidate = Path("candidate").resolve()
git = "/git/git"
kinds = ("blob", "tree", "commit")


def run(*args, data=b""):
    return subprocess.run(args, input=data, capture_output=True)


def ok(*args, data=b""):
    result = run(*args, data=data)
    assert result.returncode == 0, (args, result.stderr[:200])
    return result.stdout


def check(kind, body, literal=False):
    wire = bytes([kinds.index(kind)]) + body
    frame = ok(candidate, data=wire)
    expected = kind.encode() + b" " + str(len(body)).encode() + b"\0" + body
    assert frame == expected, (kind, len(body))
    flags = ["--literally"] if literal else []
    oid = ok(git, "hash-object", "-w", *flags, "-t", kind, "--stdin", data=body)
    assert oid == hashlib.sha1(frame).hexdigest().encode() + b"\n"
    path = Path(".git/objects") / oid[:2].decode() / oid[2:-1].decode()
    assert zlib.decompress(path.read_bytes()) == frame
    if not literal:
        assert ok(git, "cat-file", kind, oid.strip()) == body
    return oid.strip()


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    ok(git, "init", "-q", "--object-format=sha1")
    os.environ.update(GIT_AUTHOR_NAME="A", GIT_AUTHOR_EMAIL="a@example.org",
                      GIT_COMMITTER_NAME="C", GIT_COMMITTER_EMAIL="c@example.org",
                      GIT_AUTHOR_DATE="1117148400 +0000", GIT_COMMITTER_DATE="1117150200 +0000")

    blob = check("blob", b"abc")
    check("tree", b"")
    tree = ok(git, "mktree", data=b"100644 blob " + blob + b"\tfile\n").strip()
    assert tree == check("tree", ok(git, "cat-file", "tree", tree))
    root = ok(git, "commit-tree", tree, data=b"root\n").strip()
    commit = ok(git, "cat-file", "commit", root)
    assert root == check("commit", commit)
    for n in (999, 1000, 9999):
        check("commit", commit.ljust(n, b"x"))
    # 32 bytes per file with a four-byte name. Fill the remainder in the last name.
    for n in (99, 100, 999, 1000, 9999):
        entries = [b"100644 %04d" % i for i in range(n // 32)]
        entries[-1] += b"x" * (n % 32)
        body = b"".join(e + b"\0" + bytes.fromhex(blob.decode()) for e in entries)
        assert len(body) == n
        check("tree", body)
    print("PASS 12 validated objects including Git mktree and commit-tree")
    for kind in kinds:
        sample = ok(candidate, data=bytes([kinds.index(kind)]) + b"abc")
        print("  %s  %r" % (kind, sample))
    assert run(git, "hash-object", "-t", "commit", "--stdin").returncode != 0
    rng = random.Random(8)
    sizes = [0, 1, 8, 9, 10, 11, 98, 99, 100, 101, 998, 999, 1000, 1001, 9998, 9999]
    sizes += rng.sample(range(1024, 9998), 16)
    for n in sizes:
        body = rng.randbytes(n)
        ids = {check(kind, body, literal=kind != "blob") for kind in kinds}
        assert len(ids) == 3
    print("PASS 96 frames matched inflated loose objects and Git IDs")
    print("PASS empty commit requires literal mode, empty blob and tree do not")
    for wire in [b"", b"\x03", b"\xffabc"] + [bytes([i]) + b"x"*10000 for i in range(3)]:
        proc = run(candidate, data=wire)
        assert (proc.returncode, proc.stdout) == (2, b"")
    print("PASS missing or invalid selector and 10000-byte rejection for all types")
