"""Check flat diffs against Git's raw tree bodies in a disposable repository."""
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


def tree(rows):
    listing = b"".join(b"100644 blob "+oid+b"\t"+p+b"\0" for p,oid in rows)
    oid = git("mktree","-z",data=listing).strip()
    return oid,git("cat-file","tree",oid)


def proposal(old,new):
    a,b = dict(old),dict(new)
    out = packet(old)+packet(new)
    for p in sorted(a.keys()|b.keys()):
        x,y = a.get(p,b""),b.get(p,b"")
        code = 0 if x==y else 65 if not x else 68 if not y else 77
        out += bytes([len(x),len(y),code])+len(p).to_bytes(2,"big")+x+y+p
    return out


def frames(x,y):
    return len(x).to_bytes(2,"big")+len(y).to_bytes(2,"big")+x+y


def compare(old,new):
    a,x = tree(old)
    b,y = tree(new)
    expected = git("diff","--name-status","-z","--no-renames",a,b,"--")
    assert run(checker,data=frames(x,y)+proposal(old,new)) == expected
    return x,y,expected


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    git("init","-q","--template=","--object-format=sha1")
    a,b = [git("hash-object","-w","--stdin",data=data).strip() for data in (b"abc",bytes(range(256)))]
    old = [(b"a",a),(b"a.c",a),(b"gone",b),(b"z\t\n",a)]
    new = [(b"a",a),(b"a.c",b),(b"z\t\n",b),(b"\xff",b)]
    x,y,expected = compare(old,new)
    assert expected == b"M\0a.c\0D\0gone\0M\0z\t\n\0A\0\xff\0"
    for left,right in (([],[]),(old,[]),([],new),(old,old),(new,old)):
        compare(left,right)
    cap = [(b"%03d"%i+b"x"*(48 if i<15 else 47),a) for i in range(128)]
    print("PASS 7 Git diffs including mixed raw names and 256 changed paths")
    shortened = proposal(old[1:],new[1:])
    assert run(diff,data=shortened)==expected
    assert not run(checker,data=frames(x,y)+shortened,status=2)
    print("PASS shared omission leaves Git output identical but fails tree checks")
    good = proposal(old,new)
    wrong = proposal(old,[(b"a",a),(b"a.c",b),(b"z\t\n",b),(b"\xff",a)])
    assert run(diff,data=wrong)==expected
    for data in (frames(x,y)+wrong,frames(x,y)+proposal(old[1:],new),
                 frames(x,y)+proposal(old,new[1:]),frames(y,x)+good,
                 frames(x[:-1],y)+good,frames(x,y[:-1])+good,frames(x,y)+good[:-1],
                 frames(x,y)+good+b"x",frames(x,y)+good.replace(b"((M",b"((A"),
                 frames(x,y.replace(b"100644",b"100755"))+good):
        assert not run(checker,data=data,status=2)
    print("PASS 10 rejected inputs including a substituted ID with unchanged status")
