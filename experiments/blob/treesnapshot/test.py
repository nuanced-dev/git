"""Check snapshots against Git's raw tree bodies in a disposable repository."""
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
    assert not run(checker,data=packet(rows)+body)
    return tree


def reject(rows,body):
    assert not run(checker,data=packet(rows)+body,status=2)


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    git("init","-q","--template=","--object-format=sha1")
    a,b = [git("hash-object","-w","--stdin",data=data).strip() for data in (b"abc",bytes(range(256)))]
    empty = compare([])
    sub = compare([(0,b"leaf",a)])
    compare([(1,b"x"*255,sub)])
    rows = [(0,b"a.c",a),(1,b"a",sub),(0,b"a0",b),(1,b"d\t\n",empty),(0,b"\xff",a)]
    compare(rows)
    cap = [(i%2,b"%03d"%i+b"x"*(48 if i<79 else 47),sub if i%2 else b) for i in range(128)]
    assert len(raw(cap))==9999
    compare(cap)
    print("PASS 5 Git trees including raw names and 128 entries in 9999 bytes")
    body = raw(rows)
    for changed in (rows[::-1],rows[:-1],rows[1:],rows+rows[:1]):
        reject(changed,body)
    for i,(d,p,oid) in enumerate(rows):
        for item in ((1-d,p,oid),(d,p+b"x",oid),(d,p,oid.upper()),(d,p,empty if oid==sub else sub)):
            reject(rows[:i]+[item]+rows[i+1:],body)
    print("PASS 24 altered snapshots rejected including swapped directory IDs")
    for i in range(len(body)):
        reject(rows,body[:i])
    print("PASS all",len(body),"proper byte prefixes rejected")
    for bad in (rows[1:2]+rows[:1]+rows[2:],[(0,b"a",a)]+rows,
                [(0,b"a/b",b)],[(1,b"d"*256,empty)],cap[:-1]+[(1,b"127"+b"x"*48,sub)],
                [(0,b"%03d"%i,a) for i in range(129)]):
        reject(bad,raw(bad))
    reject(rows,body.replace(b"40000 ",b"040000 "))
    reject(rows,body.replace(b"100644 ",b"100755 "))
    reject([(2,b"a",sub)],raw([(1,b"a",sub)]))
    print("PASS 9 invalid cases including wrong order and a repeated name")
