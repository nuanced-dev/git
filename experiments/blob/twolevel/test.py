"""Check snapshots against Git's raw tree bodies in a disposable repository."""
from files import pairs, prepare
import os
from pathlib import Path
import subprocess
import tempfile

here = Path.cwd()
checker = here/"candidate"
for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]
os.environ.update(GIT_EXEC_PATH="/git",GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL="/dev/null")


def run(*args,data=b"",status=0):
    p = subprocess.run(args,input=data,capture_output=True,timeout=30)
    assert p.returncode == status, (args,p.returncode,p.stderr[:160])
    return p.stdout


def git(*args,**kw):
    return run("/git/git",*args,**kw)


def report(tree, status=0):
    return run("python3",here/"files.py",".git/objects",tree,status=status)


def make(rows):
    listing = b"".join((b"040000 tree " if d else b"100644 blob ")+oid+b"\t"+p+b"\0"
                       for d,p,oid in rows)
    tree = git("mktree","-z",data=listing).strip()
    return tree


def compare(rows):
    tree = make(rows)
    assert git("ls-tree","-rz",tree)==report(tree)
    return tree


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    git("init","-q","--template=","--object-format=sha1")
    a,b = [git("hash-object","-w","--stdin",data=data).strip() for data in (b"abc",bytes(range(256)))]
    empty = compare([])
    x = compare([(0,b"leaf",a)])
    y = compare([(0,b"leaf",b)])
    mixed = compare([(0,b"raw\t\n",a),(0,b"\xff",b)])
    rows = [(0,b"a.c",a),(1,b"a",mixed),(0,b"a0",b),(1,b"empty",empty),
            (1,b"same",mixed),(1,b"\xff",y)]
    root = compare(rows)
    long = make([(0,b"n"*255,b)])
    compare([(1,b"p"*255,long)])
    print("PASS 6 recursive Git listings including shared trees and a 511-byte path")
    start, files, frame = prepare(".git/objects",root)
    assert files[1]==(b"a/raw\t\n",a)
    for bad in ([],files[::-1],files[1:],files[:-1],files+files[:1],files[:1]+files[2:],
                files[:1]+[(b"a.raw\t\n",a)]+files[2:],
                files[:1]+[(files[1][0],b)]+files[2:],
                files[:1]+[(b"same/raw\t\n",a)]+files[2:]):
        assert not run(checker,data=start+pairs(bad)+frame,status=2)
    print("PASS 9 invalid lists refused including separator and child ID changes")
    cap = [(1,b"%03d"%i,x) for i in range(128)]
    compare(cap)
    extra = make(cap[:-1]+[(1,b"127",mixed)])
    assert len(git("ls-tree","-rz",extra).split(b"\0"))==130
    assert not report(extra,2)
    deep = make([(1,b"outer",root)])
    assert git("ls-tree","-rz",deep)
    assert not report(deep,2)
    print("PASS 128 paths match Git, 129 paths and a third level refused")
    last = Path(".git/objects")/y[:2].decode()/y[2:].decode()
    last.write_bytes(b"broken")
    assert not report(root,2)
    print("PASS corrupt final subtree leaves stdout empty")
