"""Compare tree components in an isolated Git repository, including broken targets."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

git = "/git/git"
resolver = Path("resolve.py").resolve()
candidate = resolver.with_name("candidate")
for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]
os.environ.update(GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="test@example.org",
                  GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="test@example.org",
                  GIT_AUTHOR_DATE="1117148400 +0000", GIT_COMMITTER_DATE="1117148400 +0000")


def run(*args, data=b"", status=0):
    p = subprocess.run(args, input=data, capture_output=True, timeout=30)
    assert p.returncode == status, (args, p.returncode, p.stderr[:160])
    if status:
        assert not p.stdout
    return p.stdout


def resolve(oid, name, status=0):
    return run(sys.executable, resolver, root, oid, name, status=status)


def store(raw):
    return run(git, "hash-object", "-w", "-t", "tree", "--literally", "--stdin", data=raw).strip()


def piece(name, oid, directory=False):
    return (b"40000 " if directory else b"100644 ") + name + b"\0" + bytes.fromhex(oid.decode())


def compare(tree, expected):
    listing = run(git, "ls-tree", "-z", tree)
    assert listing == b"".join((b"040000 tree " if d else b"100644 blob ") + oid +
                               b"\t" + n + b"\0" for n, oid, d in expected)
    for name, oid, directory in expected:
        actual = resolve(tree, name)
        assert actual == run(git, "rev-parse", "--verify", tree+b":"+name) == oid+b"\n"
        if name in (b"a.c", b"a", b"a0"):
            print("  %-6s %-5s %s" % (name.decode(), "tree" if directory else "blob",
                                       actual[:12].decode()))


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    run(git, "init", "-q", "--object-format=sha1")
    root = Path(".git/objects")
    empty = run(git, "mktree").strip()
    names = [b"a.c", b"a", b"a0", b"aa", b"b\t\n", b"c"*255, b"file", b"file1", b"\xff"]
    entries = [(n, empty if n == b"a" else run(git, "hash-object", "-w", "--stdin",
               data=n).strip(), n == b"a") for n in names]
    tree = run(git, "mktree", "-z", data=b"".join(
        (b"040000 tree " if d else b"100644 blob ") + oid + b"\t" + n + b"\0"
        for n, oid, d in reversed(entries))).strip()
    compare(tree, entries)
    print("PASS nine Git names including binary, tab, LF and 255 bytes")
    for t, n in [(empty,b"a"), (tree,b"A"), (tree,b"fil"), (tree,b"file2")]:
        run(git, "rev-parse", "--verify", t+b":"+n, status=128)
        resolve(t, n, 2)
    print("PASS four absent names including empty tree and prefixes")
    big = [("%02x" % i).encode() for i in range(256)]
    big += [b"z"+bytes([i]) for i in range(65,153)]
    big[-1] += b"x"*23
    raw = b"".join(piece(n, empty, True) for n in big)
    assert len(raw) == 9999
    tip = store(raw)
    assert resolve(tip, big[-1]) == run(git, "rev-parse", "--verify", tip+b":"+big[-1])
    resolve(store(raw+b"x"), big[0], 2)
    print("PASS final entry of 344 at 9999 bytes and over-cap rejection")
    blob = entries[0][1]
    head = piece(b"a",blob)
    for raw in [head+b"!", head+head, head+piece(b"a.c",blob)+piece(b"a",empty,True),
                head+piece(b"A",blob), head+piece(b"x/y",blob), head[:-1],
                head.replace(b"100644", b"100755")]:
        resolve(store(raw), b"a", 2)
    for n in (b"", b"a/", b"a.c/x", b"c"*256):
        resolve(tree,n,2)
    resolve(blob,b"a",2)
    print("PASS seven invalid or excluded trees and five invalid requests")
    for target, directory in [(blob,True), (empty,False), (b"0"*40,False)]:
        resolve(store(piece(b"x",target,directory)),b"x",2)
    def path(oid):
        return root / oid[:2].decode() / oid[2:].decode()
    path(blob).unlink()
    path(blob).write_bytes(path(empty).read_bytes())
    resolve(tree, b"a.c", 2)
    print("PASS four mistyped, missing or substituted targets")
    for packet in (b"", b"\1", b"\1\5a", b"\0\1a"+head, b"\1\3a\0b"+head):
        run(candidate,data=packet,status=2)
    print("PASS five direct packet rejections")
