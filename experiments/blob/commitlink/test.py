"""Compare explicit links in an isolated Git repository, including broken targets."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

git = "/git/git"
resolver = Path("resolve.py").resolve()
candidate = resolver.with_name("candidate")
selectors = (b"^{tree}", b"^1", b"^2")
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


def resolve(oid, op, status=0):
    return run(sys.executable, resolver, root, oid, op, status=status)


def loose(raw):
    return run(git, "hash-object", "-w", "-t", "commit", "--literally", "--stdin", data=raw).strip()


def path(oid):
    return root / oid[:2].decode() / oid[2:].decode()


def commit(tree, parents, msg):
    options = [arg for p in parents for arg in ("-p", p)]
    oid = run(git, "commit-tree", tree, *options, data=msg).strip()
    links = [tree, *parents]
    for i, op in enumerate(selectors):
        if i < len(links):
            actual = resolve(oid, op)
            assert actual == run(git, "rev-parse", "--verify", oid+op) == links[i]+b"\n"
        else:
            run(git, "rev-parse", "--verify", oid+op, status=128)
            resolve(oid, op, 2)
    return oid


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    run(git, "init", "-q", "--object-format=sha1")
    root = Path(".git/objects")
    blob = run(git, "hash-object", "-w", "--stdin", data=b"file").strip()
    empty = run(git, "mktree").strip()
    tree = run(git, "mktree", data=b"100644 blob " + blob + b"\tfile\n").strip()
    initial = commit(empty, [], b"root\n")
    left = commit(tree, [initial], b"left")
    right = commit(empty, [initial], b"right")
    merge = commit(tree, [left, right], b"merge\n\nparent " + initial)
    reverse = commit(tree, [right, left], b"merge\n")
    for oid in (merge, reverse):
        print("  %s  ^1 %s  ^2 %s" % tuple(x[:12].decode() for x in
              (oid, resolve(oid, b"^1"), resolve(oid, b"^2"))))
    print("PASS 11 exact Git lookups and four absent parents")
    assert resolve(resolve(merge, b"^2").strip(), b"^1") == initial + b"\n"
    print("PASS two successive parent steps reach the root")
    raw = run(git, "cat-file", "commit", merge)
    bounded = raw.ljust(9999, b"x")
    assert resolve(loose(bounded), b"^2") == right + b"\n"
    for bad in (bounded+b"x", raw[:-2]+b"\0", raw.replace(b"author ", b"parent "+initial+b"\nauthor "),
                raw.replace(b"author ", b"encoding UTF-8\nauthor "), raw[:50]):
        resolve(loose(bad), b"^1", 2)
    for op in (b"^3", b"^0", b"^", b"~1"):
        resolve(merge, op, 2)
    for source in (blob, tree, merge.upper(), b"0"*40):
        resolve(source, b"^{tree}", 2)
    print("PASS 9999 bytes and 13 unsupported source or selector cases")
    for wrong in (blob, left, b"0"*40):
        resolve(loose(raw.replace(tree, wrong, 1)), b"^{tree}", 2)
    for wrong in (tree, blob, b"0"*40):
        resolve(loose(raw.replace(left, wrong, 1)), b"^1", 2)
    for op, target in ((b"^1", left), (b"^{tree}", tree)):
        original = path(target).read_bytes()
        path(target).unlink()
        path(target).write_bytes(path(blob).read_bytes())
        resolve(merge, op, 2)
        path(target).write_bytes(original)
    print("PASS eight wrong-type, missing or substituted targets rejected")
    for prefix in (b"", b"\2", b"\2\3"+raw, b"\1\0"+raw):
        run(candidate, data=prefix, status=2)
    print("PASS four direct protocol and source-type rejections")
