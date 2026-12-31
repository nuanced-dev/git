"""Compare filenames observed on disk, then challenge the complete byte alphabet."""
import os
import random
import re
import subprocess
import tempfile
from pathlib import Path

exe = Path("candidate").resolve()
git = "/git/git"


def call(*args, data=b""):
    return subprocess.run(args, input=data, check=True, stdout=subprocess.PIPE).stdout


def check(wire):
    op, value = wire[:1], wire[1:]
    if op == b"\0" and re.fullmatch(b"[a-f0-9]{40}", value):
        want = 0, value[:2] + b"/" + value[2:]
    elif op == b"\1" and re.fullmatch(b"[a-f0-9]{2}/[a-f0-9]{38}", value):
        want = 0, value.replace(b"/", b"")
    else:
        want = 2, b""
    got = subprocess.run([exe], input=wire, capture_output=True)
    assert (got.returncode, got.stdout) == want, wire
    return got.stdout


def files(root):
    return {f.relative_to(root).as_posix().encode() for f in root.rglob("*") if f.is_file()}


def store(*args, data=b""):
    before = files(root)
    oid = call(git, *args, data=data).strip()
    path, = files(root) - before
    assert check(b"\0" + oid) == path
    assert check(b"\1" + path) == oid
    return oid


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    os.environ.update(GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="test@example.org",
                      GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="test@example.org",
                      GIT_AUTHOR_DATE="1117148400 +0000", GIT_COMMITTER_DATE="1117150200 +0000")
    call(git, "init", "-q", "--object-format=sha1")
    for directory in (".git/objects", "other"):
        root = Path(directory)
        if directory == "other":
            root.mkdir()
            os.environ["GIT_OBJECT_DIRECTORY"] = str(root.resolve())
        rng = random.Random(10)
        for n in (0, 1, 9, 10, 99, 100, 255, 999, 1000, 9999):
            blob = store("hash-object", "-w", "--stdin", data=rng.randbytes(n))
        tree = store("mktree", data=b"100644 blob " + blob + b"\tfile\n")
        commit = store("commit-tree", tree, data=b"root\n")
        assert call(git, "cat-file", "-t", commit.upper()) == b"commit\n"
        assert not check(b"\0" + commit.upper())
        print("PASS 12 actual loose object paths under", directory)
    print("  ID   ", commit.decode())
    name = check(b"\0" + commit)
    print("  path ", name.decode())
    print("  read ", check(b"\1" + name).decode())
    print("PASS Git resolves uppercase IDs, strict path format excludes them")

for wire in (b"", b"\2"+commit, b"\0"+commit[:-1], b"\0"+commit+b"\n", b"\0"+b"a"*64,
             b"\1../"+name[3:], b"\1"+name+b"/", b"\1/"+name, b"\1"+name[1:],
             b"\1"+name[:3]+b"../"+name[6:], b"\1"+name.replace(b"/", b"\\")):
    assert not check(wire)
print("PASS 11 protocol, length and traversal cases rejected")
for i in range(256):
    oid = b"%02x" % i + b"0"*38
    assert check(b"\1" + check(b"\0" + oid)) == oid
print("PASS all 256 two-digit directory prefixes round trip")
for pos in (0, 2, 40):
    accepted = sum(bool(check(b"\1" + name[:pos] + bytes([b]) + name[pos+1:])) for b in range(256))
    assert accepted == (1 if pos == 2 else 16)
print("PASS 768 byte probes across directory, separator and filename")
