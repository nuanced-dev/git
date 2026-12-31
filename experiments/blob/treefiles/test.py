"""Compare recursive tree listings in an isolated Git repository, including broken targets."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

git = "/git/git"
resolver = Path("cli.py").resolve()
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


def args(oid):
    return ("--git-dir", ".git", "ls-tree", "-rz", "--name-only", oid)


def listing(oid, status=0):
    return run(sys.executable,resolver,*args(oid),status=status)


def write_tree(raw):
    return run(git,"hash-object","-w","-t","tree","--literally","--stdin",data=raw).strip()


def compare(oid, paths):
    expected = b"".join(p+b"\0" for p in paths)
    assert run(git,*args(oid)) == listing(oid) == expected


def entry(name, oid, directory=False):
    return (b"40000 " if directory else b"100644 ")+name+b"\0"+bytes.fromhex(oid.decode())


def chain(parts):
    oid = write_tree(entry(parts[-1],blob))
    for name in reversed(parts[:-1]):
        oid = write_tree(entry(name,oid,True))
    return oid


os.environ.update(GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL="/dev/null")
with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    run(git,"init","-q","--template=","--object-format=sha1")
    blob = run(git,"hash-object","-w","--stdin",data=b"file").strip()
    empty = write_tree(b"")
    compare(empty,[])
    raw = [b"b",b"d\t\n",b"\xff"]
    sub = write_tree(b"".join(entry(n,blob) for n in raw))
    compare(sub,raw)
    root = write_tree(entry(b"a.c",blob)+entry(b"a",sub,True)+entry(b"a0",blob)
                      +entry(b"empty",empty,True)+entry(b"z",sub,True))
    compare(root,[b"a.c"]+[b"a/"+n for n in raw]+[b"a0"]+[b"z/"+n for n in raw])
    print("PASS empty, raw and shared subtree listings match Git in stored order")
    edge = [b"x"*255]*15+[b"y"*254]
    compare(chain(edge),[b"/".join(edge)])
    for parts in [edge[:-1]+[b"y"*255],[b"a"]*17]:
        oid = chain(parts)
        assert run(git,*args(oid)) == b"/".join(parts)+b"\0"
        listing(oid,2)
    print("PASS 4094 bytes at depth 16, two longer Git paths excluded")
    for name in [b"",b".",b"..",b"x/y",b"x\0y",b"x"*256]:
        run(candidate,data=b"\0\0"+name,status=2)
    for target in [b"1"*40,blob,write_tree(entry(b"x",blob)[:-1])]:
        listing(write_tree(entry(b"a",blob)+entry(b"b",target,True)),2)
    target = Path(".git/objects")/sub[:2].decode()/sub[2:].decode()
    target.write_bytes(b"corrupt")
    listing(root,2)
    print("PASS 6 invalid names and 4 broken subtrees refused without partial output")
    names = [b"%03d"%i for i in range(129)]
    compare(write_tree(b"".join(entry(n,blob) for n in names[:128])),names[:128])
    listing(write_tree(b"".join(entry(n,blob) for n in names)),2)
    shared = write_tree(entry(b"a",empty,True)+entry(b"b",empty,True))
    for _ in range(6):
        shared = write_tree(entry(b"a",shared,True)+entry(b"b",shared,True))
    listing(shared,2)
    print("PASS 128 files match Git, file overflow and repeated directory overflow refused")
