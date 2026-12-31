"""Check snapshots against Git's raw tree bodies in a disposable repository."""
import hashlib
from read import load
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


def packet(rows):
    return bytes([len(rows)])+b"".join(bytes([d])+oid+len(p).to_bytes(2,"big")+p
                                      for d,p,oid in rows)


def raw(rows):
    return b"".join((b"40000 " if d else b"100644 ")+p+b"\0"+bytes.fromhex(oid.decode())
                    for d,p,oid in rows)


def compare(rows):
    listing = b"".join((b"040000 tree " if d else b"100644 blob ")+oid+b"\t"+p+b"\0"
                       for d,p,oid in rows)
    tree = git("mktree","-z",data=listing).strip()
    assert git("ls-tree","-z",tree)==listing
    body = git("cat-file","tree",tree)
    assert body==raw(rows)
    frame = load(".git/objects",path(tree))
    assert frame == wrap(body)
    return tree,frame


def path(oid):
    return oid[:2]+b"/"+oid[2:]


def digest(frame):
    return hashlib.sha1(frame).hexdigest().encode("ascii")


def wrap(body):
    return b"tree %d\0"%len(body)+body


def edge(parent,rows,key,oid,children,frame,status=0):
    data = (oid+path(oid)+digest(frame)+bytes([len(key)])+len(parent).to_bytes(2,"big")
            +key+parent+packet(rows)+packet(children)+frame)
    assert not run(checker,data=data,status=status)


def check(root,rows,key,oid,children,frame):
    assert git("rev-parse","--verify",root+b":"+key).strip()==oid
    assert git("ls-tree","-z",root+b":"+key)==git("ls-tree","-z",oid)
    edge(git("cat-file","tree",root),rows,key,oid,children,frame)


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    git("init","-q","--template=","--object-format=sha1")
    a,b = [git("hash-object","-w","--stdin",data=data).strip() for data in (b"abc",bytes(range(256)))]
    empty,fe = compare([])
    left = [(0,b"leaf",a)]
    right = [(0,b"leaf",b)]
    x,fx = compare(left)
    y,fy = compare(right)
    rows = [(0,b"a.c",a),(1,b"a",x),(0,b"a0",b),(1,b"d\t\n",y),(1,b"same",x),(1,b"\xff",empty)]
    root,fr = compare(rows)
    check(root,rows,b"a",x,left,fx)
    check(root,rows,b"d\t\n",y,right,fy)
    check(root,rows,b"same",x,left,fx)
    check(root,rows,b"\xff",empty,[],fe)
    top = [(1,b"outer",root)]
    check(compare(top)[0],top,b"outer",root,rows,fr)
    cap = [(1,b"%03d"%i,x) for i in range(128)]
    check(compare(cap)[0],cap,b"127",x,left,fx)
    print("PASS 6 Git directory lookups including raw names and entry 128")
    parent = raw(rows)
    edge(parent,rows,b"a",y,right,fy,2)
    edge(parent,rows,b"d\t\n",x,left,fx,2)
    forged = rows[:1]+[(1,b"a",y)]+rows[2:]
    edge(parent,forged,b"a",y,right,fy,2)
    print("PASS both sibling swaps and a forged parent listing refused")
    assert git("cat-file","-t",root+b":a.c")==b"blob\n"
    git("rev-parse","--verify","--quiet",root+b":missing",status=1)
    for key in (b"a.c",b"missing",b"a/leaf",b"",b"A"):
        edge(parent,rows,key,x,left,fx,2)
    file_only = [(0,b"a",x)]
    edge(raw(file_only),file_only,b"a",x,left,fx,2)
    print("PASS file mode, missing names and nested path refused")
    for body,listing,children,frame in ((parent[:-1],rows,left,fx),(parent,rows[:-1],left,fx),
                                        (parent,rows,right,fx),(parent,rows,left,fx[:-1])):
        edge(body,listing,b"a",x,children,frame,2)
    print("PASS damage to either tree or either listing refused")
