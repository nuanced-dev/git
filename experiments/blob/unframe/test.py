"""Compare with Git's loose objects and a separate delimiter-based parser."""
import os
from pathlib import Path
import random
import re
import subprocess
import tempfile
import zlib

git = "/git/git"
reader = Path("unframe").resolve()
writer = Path("frames").resolve()
kinds = (b"blob", b"tree", b"commit")


def ok(*args, data=b""):
    return subprocess.run(args, input=data, stdout=subprocess.PIPE, check=True).stdout


def compare(raw):
    header, sep, body = raw.partition(b"\0")
    fields = re.fullmatch(rb"(blob|tree|commit) (0|[1-9][0-9]{0,3})", header)
    valid = bool(sep and fields and int(fields[2]) == len(body))
    expected = (0, bytes([kinds.index(fields[1])]) + body) if valid else (2, b"")
    result = subprocess.run([reader], input=raw, capture_output=True)
    assert (result.returncode, result.stdout) == expected, (raw[:40], result.returncode)
    return valid


def stored(kind, body, literal=False):
    flags = ["--literally"] if literal else []
    oid = ok(git, "hash-object", "-w", "-t", kind, *flags, "--stdin", data=body).strip().decode()
    path = Path(".git/objects") / oid[:2] / oid[2:]
    raw = zlib.decompress(path.read_bytes())
    wire = ok(reader, data=raw)
    assert wire == bytes([kinds.index(kind)]) + body
    assert ok(writer, data=wire) == raw
    if not literal:
        assert ok(git, "cat-file", "-t", oid) == kinds[wire[0]] + b"\n"
        assert ok(git, "cat-file", kind, oid) == wire[1:]
    return oid


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    ok(git, "init", "-q", "--object-format=sha1")
    os.environ.update(GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="test@example.org",
                      GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="test@example.org",
                      GIT_AUTHOR_DATE="1117148400 +0000", GIT_COMMITTER_DATE="1117150200 +0000")
    blob = stored(b"blob", b"tree 0\0\xff")
    stored(b"tree", b"")
    tree = ok(git, "mktree", data=b"100644 blob " + blob.encode() + b"\tname\n").strip()
    assert stored(b"tree", ok(git, "cat-file", "tree", tree)).encode() == tree
    commit = ok(git, "commit-tree", tree, data=b"header\n\nbody").strip()
    assert stored(b"commit", ok(git, "cat-file", "commit", commit)).encode() == commit
    print("PASS Git cat-file agrees on types and bodies for four real objects")

    rng = random.Random(9)
    for n in (0, 1, 8, 9, 10, 11, 98, 99, 100, 101, 998, 999, 1000, 1001, 9998, 9999):
        body = rng.randbytes(n)
        for kind in kinds:
            stored(kind, body, literal=kind != b"blob")
    print("PASS 48 inflated Git frames including decimal transitions and 9999 bytes")

    for kind in kinds:
        for size in (b"", b"00", b"+0", b" 0", b"-0", b"1", b"0 ", b"0\n", b"\xff"):
            assert not compare(kind + b" " + size + b"\0")
        assert not compare(kind + b" 10000\0" + b"a" * 10000)
    for bad in (b"", b"tag 0\0", b"Tree 0\0", b"blob 0", b"tree 0\0\0", b"commit\t0\0"):
        assert not compare(bad)
    print("PASS 36 invalid or unsupported frames rejected with empty output")

    accepted = rejected = 0
    for kind in kinds:
        sample = kind + b" 3\0a\0b"
        print("  %r -> %r" % (sample, ok(reader, data=sample)))
        for i, byte in enumerate(sample):
            for bit in range(8):
                changed = sample[:i] + bytes([byte ^ (1 << bit)]) + sample[i+1:]
                if compare(changed):
                    accepted += 1
                else:
                    rejected += 1
    assert (accepted, rejected) == (72, 184)
    print("PASS all 256 one-bit changes across three fixtures")
    print("  72 payload changes recovered, 184 header changes rejected")
