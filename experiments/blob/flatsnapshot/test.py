"""Check snapshots against Git's raw tree bodies in a disposable repository."""
import os
from pathlib import Path
import subprocess
import tempfile

here = Path.cwd()
checker = here/"candidate"
diff = here.parent/"diffcheck/candidate"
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
    return bytes([len(rows)])+b"".join(oid+len(p).to_bytes(2,"big")+p for p,oid in rows)


def verify(rows,body,status=0):
    assert not run(checker,data=packet(rows)+body,status=status)


def entry(p,oid):
    return b"100644 "+p+b"\0"+bytes.fromhex(oid.decode())


def compare(rows):
    listing = b"".join(b"100644 blob "+oid+b"\t"+p+b"\0" for p,oid in rows)
    tree = git("mktree","-z",data=listing).strip()
    assert git("ls-tree","-z",tree) == listing
    body = git("cat-file","tree",tree)
    assert body == b"".join(entry(p,oid) for p,oid in rows)
    verify(rows,body)
    return body


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    git("init","-q","--template=","--object-format=sha1")
    a,b = [git("hash-object","-w","--stdin",data=data).strip() for data in (b"abc",bytes(range(256)))]
    compare([])
    compare([(b"x"*255,a)])
    rows = [(b"a",a),(b"a.c",b),(b"z\t\n",a),(b"\xff",b)]
    body = compare(rows)
    cap = [(b"%03d"%i+b"x"*(48 if i<15 else 47),a) for i in range(128)]
    assert len(compare(cap)) == 9999
    print("PASS 4 Git listings and bodies including 128 files in 9999 bytes")
    for bad in (rows[::-1],rows[:-1],rows[1:],rows[:1]+rows,rows+[(b"zz",a)],
                [(b"a",b)]+rows[1:],[(b"a",a.upper())]+rows[1:],[(b"A",a)]+rows[1:]):
        verify(bad,body,2)
    print("PASS 8 snapshot changes rejected including case, order and ID substitution")
    directory = b"40000 a\0"+bytes.fromhex(git("mktree").strip().decode())
    for bad in (body[:-1],body+b"x",body.replace(b"100644",b"100755"),body.replace(b"a.c",b"a/b"),
                body.replace(b"a.c",b"a"),body.replace(b"a.c",b"A"),directory):
        verify(rows,bad,2)
    verify([(b"a",directory[8:].hex().encode())],directory,2)
    verify(cap, b"".join(entry(p,o) for p,o in cap)+b"x",2)
    many = [(b"%03d"%i,a) for i in range(129)]
    large = b"".join(entry(p,o) for p,o in many)
    verify(many,large,2)
    verify(many[:-1],large,2)
    print("PASS directory, malformed bodies, 10000 bytes and 129 entries refused")
    reduced = rows[1:]
    clean = b"".join(bytes([40,40,0])+len(p).to_bytes(2,"big")+o+o+p for p,o in reduced)
    assert not run(diff,data=packet(reduced)*2+clean)
    verify(reduced,body,2)
    print("PASS M77 accepts a consistent omission, M78 rejects it against the tree")
