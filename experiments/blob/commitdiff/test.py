"""Check snapshots against Git's raw tree bodies in a disposable repository."""
from diff import source, packet, prepare, proposal
import hashlib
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


for role in ("AUTHOR","COMMITTER"):
    for key,value in (("NAME","Test"),("EMAIL","test@example.org"),("DATE","1117148400 +0000")):
        os.environ[f"GIT_{role}_{key}"] = value


def commit(tree,*parents):
    args = [arg for p in parents for arg in ("-p",p)]
    return git("commit-tree",tree,*args,"-m","fixture").strip()


def compare(x,y):
    return check(commit(x),commit(y))


def check(x,y):
    expected = git("diff","--no-renames","--name-status","-z",x,y,"--")
    assert report(x,y)==expected
    return expected


def changed(tree, key, oid):
    prefix, files, frame = tree
    return prefix, [(p,oid if p==key else o) for p,o in files if p!=key or oid], frame


def reject(x,y):
    data = headers+packet(x)+packet(y)+proposal(x[1],y[1])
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
    first,second = commit(old),commit(new)
    merge = commit(new,first,second)
    check(first,merge)
    assert check(second,merge)==b""
    print("PASS merge compared with both parents including equal trees")
    ca,cb = source(objects,first)[0],source(objects,second)[0]
    headers = ca+cb
    x,y = prepare(objects,old),prepare(objects,new)
    reject(x,x)
    reject(y,y)
    reject(y,x)
    good = packet(x)+packet(y)+proposal(x[1],y[1])
    altered = cb[123:-1]+b"!"
    # Deliberately bypass the driver's hash computation to expose the trust boundary.
    assert run(checker,data=ca+cb[:123]+altered+good)==git("diff","--no-renames","--name-status","-z",first,second,"--")
    print("LIMIT stale supplied digest permits a changed message")
    rehashed = ca+cb[:83]+hashlib.sha1(altered).hexdigest().encode()+altered
    for bad in (ca+cb[:2]+first+cb[42:],ca+cb[:83]+first+cb[123:],rehashed):
        assert not run(checker,data=bad+good,status=2)
    blob = git("hash-object","-w","--stdin",data=b"tree "+new+b"\n").strip()
    assert not run(checker,data=ca+source(objects,blob)[0]+good,status=2)
    print("PASS tree substitutions, wrong ID, digest, frame and type refused")
    reject(changed(x,b"a/same",None),changed(y,b"a/same",None))
    reject(changed(x,b"a/same",a),changed(y,b"a/same",a))
    reject(x,changed(y,b"a/\xff",b))
    print("PASS shared omission, shared ID swap and changed addition ID refused")
    data = headers+packet(x)+packet(y)+proposal(x[1],y[1])
    for bad in (data[:-1],data+b"x",headers+packet(x)+packet(y)+proposal(y[1],x[1])):
        assert not run(checker,data=bad,status=2)
    deep = make([(1,b"outer",old)])
    assert not report(first,commit(deep),2)
    print("PASS truncated, extended, reversed and deeper proposals refused")
    last = Path(objects)/right[:2].decode()/right[2:].decode()
    last.write_bytes(b"broken")
    assert not report(first,second,2)
    print("PASS damaged second tree leaves stdout empty")
