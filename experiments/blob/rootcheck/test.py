"""Check snapshots against Git's raw tree bodies in a disposable repository."""
from dirs import batch, witness, fetch, prepare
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
    return run("python3",here/"dirs.py",".git/objects",tree,status=status)


def compare(rows):
    listing = b"".join((b"040000 tree " if d else b"100644 blob ")+oid+b"\t"+p+b"\0"
                       for d,p,oid in rows)
    tree = git("mktree","-z",data=listing).strip()
    assert git("ls-tree","-d","-z",tree)==report(tree)
    return tree


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    git("init","-q","--template=","--object-format=sha1")
    a,b = [git("hash-object","-w","--stdin",data=data).strip() for data in (b"abc",bytes(range(256)))]
    empty = compare([])
    x = compare([(0,b"leaf",a)])
    y = compare([(0,b"leaf",b)])
    rows = [(0,b"a.c",a),(1,b"a",x),(0,b"a0",b),(1,b"d\t\n",empty),(1,b"same",x),(1,b"\xff",y)]
    root = compare(rows)
    compare([(1,b"outer",root)])
    print("PASS 5 Git directory listings including raw names and a shared subtree")
    objects = ".git/objects"
    prefix,frame,body,_ = fetch(objects,root)
    other = compare([(1,b"other",y)])
    alternative,_ = prepare(objects,other)
    original,_ = prepare(objects,root)
    assert not run(checker,data=alternative)
    assert not run(checker,data=original)
    for forged in (prefix[:81]+alternative[81:],prefix[:40]+alternative[40:],
                   prefix+alternative[121:-len(fetch(objects,other)[1])]+frame,
                   original[:81]+alternative[81:121]+original[121:]):
        assert not run(checker,data=forged,status=2)
    blob = git("hash-object","-w","--stdin",data=body).strip()
    wrong,_ = prepare(objects,blob)
    assert not run(checker,data=wrong,status=2)
    assert not report(blob,2)
    print("PASS sixth Git tree verified, four root substitutions and blob refused")
    dirs = [(p,o) for d,p,o in rows if d]
    records = [witness(".git/objects",p,o) for p,o in dirs]
    first,second,third,last = records
    sibling = witness(".git/objects",dirs[-1][0],x)
    for bad in ([],records[:-1],records[1:],records+[last],records[::-1],
                [third,second,first,last],records[:-1]+[sibling],
                records[:-1]+[last[:-1]+b"X"]):
        assert not run(checker,data=prefix+batch(rows,dirs,frame,bad),status=2)
    assert not run(checker,data=prefix+batch(rows[:-1],dirs[:-1],frame,records[:-1]),status=2)
    print("PASS 9 invalid batches refused including swaps of shared subtree names")
    cap = [(1,b"%03d"%i,x) for i in range(128)]
    compare(cap)
    print("PASS 128 named child listings in one batch match Git")
    def location(oid):
        return Path(".git/objects")/(oid[:2].decode())/(oid[2:].decode())
    last = location(y)
    last.write_bytes(location(x).read_bytes())
    assert not report(root,2)
    last.write_bytes(b"broken")
    assert not report(root,2)
    last.unlink()
    assert not report(root,2)
    print("PASS swapped, corrupt or missing last subtree leaves stdout empty")
