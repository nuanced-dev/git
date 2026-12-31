"""Compare ordered path unions in an isolated Git repository, including broken targets."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

git = "/git/git"
resolver = Path("paths.py").resolve()
candidate = resolver.with_name("candidate")
for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]
os.environ.update(GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="test@example.org",
                  GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="test@example.org",
                  GIT_AUTHOR_DATE="1117148400 +0000", GIT_COMMITTER_DATE="1117148400 +0000")


def run(*args, data=b"", status=0):
    p = subprocess.run(args, input=data, capture_output=True, timeout=120)
    assert p.returncode == status, (args, p.returncode, p.stderr[:160])
    if status:
        assert not p.stdout
    return p.stdout


os.environ.update(GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL="/dev/null",GIT_INDEX_VERSION="2")


def stream(names):
    return b"".join(p+b"\0" for p in names)


def stage(names):
    run(git,"read-tree","--empty")
    if names:
        run(git,"update-index","-z","--index-info",
            data=stream([b"100644 "+blob+b"\t"+p for p in names]))


def compare(left,right):
    stage(left)
    tree = run(git,"write-tree").strip()
    stage(right)
    before = index.read_bytes()
    a = run(git,"ls-tree","-rz","--name-only",tree)
    b = run(git,"ls-files","-z")
    assert a == stream(sorted(left)) and b == stream(sorted(right))
    expected = sorted(set(a.split(b"\0")[:-1]) | set(b.split(b"\0")[:-1]))
    if not left:
        # Git can synthesize the empty tree without a loose file.
        obj = Path(".git/objects")/tree[:2].decode()/tree[2:].decode()
        if not obj.exists():
            run(sys.executable,resolver,".git",tree,status=2)
            assert run(git,"hash-object","-w","-t","tree","--stdin").strip() == tree
    actual = run(sys.executable,resolver,".git",tree)
    assert actual == stream(expected)
    assert before == index.read_bytes()
    return tree


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    run(git,"init","-q","--template=","--object-format=sha1")
    blob = run(git,"hash-object","-w","--stdin",data=b"content").strip()
    index = Path(".git/index")
    compare([],[])
    compare([b"gone"],[])
    compare([],[b"new"])
    common = [b"a/b",b"a.c",b"a0",b"\xff\t\n"]
    compare(common,common)
    compare(common+[b"removed"],common+[b"new",b"a/d"])
    compare([b"a",b"z/b"],[b"a/b",b"z"])
    print("PASS 6 Git unions including raw names, shared paths and staged deletions")
    names = [b"%03d"%i for i in range(256)]
    tree = compare(names[::2],names[1::2])
    print("PASS two alternating 128-path Git lists produce 256 ordered paths")
    index.write_bytes(index.read_bytes()[:-1])
    run(sys.executable,resolver,".git",tree,status=2)
    for bad in [b"x",b"\0",b"x\0x\0",b"z\0a\0",b"../a\0",b"x//y\0",b"x/"*16+b"x\0",stream(names[:129])]:
        for a,b in [(bad,b""),(b"",bad)]:
            run(candidate,data=len(a).to_bytes(4,"big")+a+b,status=2)
    print("PASS 16 invalid input lists and one truncated index refused")
    for i in range(16):
        for j in range(16):
            a,b = [[bytes([97+k]) for k in range(4) if mask & (1<<k)] for mask in (i,j)]
            packet = len(stream(a)).to_bytes(4,"big")+stream(a)+stream(b)
            assert run(candidate,data=packet) == stream(sorted(set(a+b)))
    print("PASS all 256 pairs of subsets of four names match independent set union")
