"""Check snapshots against Git's raw tree bodies in a disposable repository."""
from diff import packet, prepare, proposal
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



def make(rows):
    listing = b"".join((b"040000 tree " if d else b"100644 blob ")+oid+b"\t"+p+b"\0"
                       for d,p,oid in rows)
    tree = git("mktree","-z",data=listing).strip()
    return tree


objects = ".git/objects"


def report(x,y,status=0):
    return run("python3",here/"diff.py",objects,x,y,status=status)


def compare(x,y):
    expected = git("diff","--no-renames","--name-status","-z",x,y,"--")
    assert report(x,y)==expected
    return expected


def changed(tree, key, oid):
    prefix, files, frame = tree
    return prefix, [(p,oid if p==key else o) for p,o in files if p!=key or oid], frame


def reject(x,y):
    data = packet(x)+packet(y)+proposal(x[1],y[1])
    assert not run(checker,data=data,status=2)


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    git("init","-q","--template=","--object-format=sha1")
    a,b = [git("hash-object","-w","--stdin",data=data).strip() for data in (b"abc",bytes(range(256)))]
    empty = make([])
    left = make([(0,b"gone",a),(0,b"same",b),(0,b"z\t\n",a)])
    right = make([(0,b"same",b),(0,b"z\t\n",b),(0,b"\xff",a)])
    old = make([(0,b"a.c",a),(1,b"a",left),(0,b"a0",b),(1,b"shared",left)])
    new = make([(0,b"a.c",b),(1,b"a",right),(0,b"a0",b),(1,b"shared",left)])
    assert compare(old,new)==b"M\0a.c\0D\0a/gone\0M\0a/z\t\n\0A\0a/\xff\0"
    for x,y in ((new,old),(empty,new),(old,empty),(old,old),(empty,empty)):
        compare(x,y)
    cap = make([(0,b"%03d"%i,a) for i in range(128)])
    output = compare(make([(1,b"x",cap)]),make([(1,b"y",cap)]))
    assert output.count(b"\0")==512
    print("PASS 7 Git diffs including nested raw names and 256 changed paths")
    x,y = prepare(objects,old),prepare(objects,new)
    reject(changed(x,b"a/same",None),changed(y,b"a/same",None))
    reject(changed(x,b"a/same",a),changed(y,b"a/same",a))
    reject(x,changed(y,b"a/\xff",b))
    print("PASS shared omission, shared ID swap and changed addition ID refused")
    data = packet(x)+packet(y)+proposal(x[1],y[1])
    for bad in (data[:-1],data+b"x",packet(x)+packet(y)+proposal(y[1],x[1])):
        assert not run(checker,data=bad,status=2)
    deep = make([(1,b"outer",old)])
    assert not report(old,deep,2)
    print("PASS truncated, extended, reversed and deeper proposals refused")
    last = Path(objects)/right[:2].decode()/right[2:].decode()
    last.write_bytes(b"broken")
    assert not report(old,new,2)
    print("PASS damaged second tree leaves stdout empty")
