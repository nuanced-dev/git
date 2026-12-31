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
    assert not run(checker,data=request(tree,rows,frame))
    return tree,frame


def path(oid):
    return oid[:2]+b"/"+oid[2:]


def digest(frame):
    return hashlib.sha1(frame).hexdigest().encode("ascii")


def wrap(body):
    return b"tree %d\0"%len(body)+body


def request(oid,rows,frame):
    return oid+path(oid)+digest(frame)+packet(rows)+frame


def reject(data):
    assert not run(checker,data=data,status=2)


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    git("init","-q","--template=","--object-format=sha1")
    a,b = [git("hash-object","-w","--stdin",data=data).strip() for data in (b"abc",bytes(range(256)))]
    empty,_ = compare([])
    left = [(0,b"leaf",a)]
    right = [(0,b"leaf",b)]
    x,fx = compare(left)
    y,fy = compare(right)
    rows = [(0,b"a.c",a),(1,b"a",x),(0,b"a0",b),(1,b"d\t\n",y),(1,b"\xff",empty)]
    root,fr = compare(rows)
    assert git("rev-parse",root+b":a").strip()==x
    assert git("rev-parse",root+b":d\t\n").strip()==y
    cap = [(i%2,b"%03d"%i+b"x"*(48 if i<79 else 47),x if i%2 else b) for i in range(128)]
    assert len(raw(cap))==9999
    compare(cap)
    print("PASS 5 loose trees match Git listings including two sibling trees")
    reject(request(x,right,fy))
    reject(x+path(y)+x+packet(left)+fx)
    reject(x+path(x)+y+packet(left)+fx)
    reject(request(x.upper(),left,fx))
    print("PASS sibling substitution, wrong path, stale digest and uppercase ID refused")
    blob = git("hash-object","-w","--stdin",data=raw(left)).strip()
    fb = load(".git/objects",path(blob))
    assert digest(fb)==blob and fb.split(b"\0",1)[1]==raw(left)
    reject(request(blob,left,fb))
    print("PASS real blob with identical tree payload refused")
    for frame in (fx[:-1],fx+b"x",fx.replace(b"tree ",b"tree 0"),wrap(raw(left)[:-1]),
                  wrap(raw(left).replace(b"100644",b"100755")),wrap(raw(rows[::-1]))):
        reject(request(digest(frame),left if frame!=wrap(raw(rows[::-1])) else rows[::-1],frame))
    for bad in (rows[::-1],rows[:-1],[(1,b"a.c",a)]+rows[1:],rows[:1]+[(1,b"a",y)]+rows[2:]):
        reject(request(root,bad,fr))
    print("PASS 6 malformed frames or bodies and 4 altered listings refused")
