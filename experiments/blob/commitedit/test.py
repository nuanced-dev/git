"""Check snapshots against Git's raw tree bodies in a disposable repository."""
from files import revision, part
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




objects = ".git/objects"


def report(x,y,status=0):
    return run("python3",here/"files.py",objects,x,y,status=status)


for role in ("AUTHOR","COMMITTER"):
    for key,value in (("NAME","Test"),("EMAIL","test@example.org"),("DATE","1117148400 +0000")):
        os.environ[f"GIT_{role}_{key}"] = value


def commit(tree,*parents):
    args = [arg for p in parents for arg in ("-p",p)]
    return git("commit-tree",tree,*args,"-m","fixture").strip()


def stage(items, *parents):
    for path, body in items.items():
        f = Path(os.fsdecode(path))
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_bytes(body)
    git("add","-A")
    return commit(git("write-tree").strip(),*parents)


def compare(x,y):
    expected = git("diff","--no-renames","--name-status","-z",x,y,"--")
    assert report(x,y) == expected
    return expected


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    git("init","-q","--template=","--object-format=sha1")
    package = here.parent/"reviewbuild"
    new = {os.fsencode(f.relative_to(package)):f.read_bytes()
           for f in package.rglob("*") if f.is_file()}
    assert len(new)==8
    old = new.copy()
    for path,pos in ((b"specs/Lib.antt",557),(b"src/lib.rt",337)):
        body = old[path]
        assert body[pos:pos+1]==b"2"
        old[path] = body[:pos]+b"1"+body[pos+1:]
    left = stage(old)
    right = stage(new,left)
    expected = compare(left,right)
    spec = b"M\0specs/Lib.antt\0"
    src = b"M\0src/lib.rt\0"
    assert expected==spec+src
    baseline = here.parent/"commitreview/candidate"

    def challenge(x,y,approved=False):
        diff = git("diff","--no-renames","--name-status","-z",x,y,"--")
        assert diff == expected
        a,u,_ = revision(objects,x)
        b,v,_ = revision(objects,y)
        data = part(a,u)+part(b,v)+diff
        assert not run(baseline,data=data)
        assert not run(checker,data=data,status=0 if approved else 2)

    challenge(left,right,True)
    print("PASS both checks accept the two M92 version edits")
    challenge(right,left)
    assert not report(right,left,2)
    print("PASS reversed commits pass M100 and fail M101")
    for path,pos in ((b"specs/Lib.antt",557),(b"src/lib.rt",337)):
        body = new[path]
        for bad in (body[:pos]+b"3"+body[pos+1:], body+b"!", body[:-1],
                    body[:pos-1]+b"!"+body[pos:], body[:pos+1]+b"!"+body[pos+2:]):
            altered = stage({**new,path:bad},left)
            challenge(left,altered)
    print("PASS 10 extra or incorrect edits pass M100 and fail M101")
    third = stage({**new,b"main.rs":new[b"main.rs"]+b"!"},left)
    assert git("diff","--no-renames","--name-status","-z",left,third,"--")==b"M\0main.rs\0"+expected
    assert not report(left,third,2)
    a,x,_ = revision(objects,left)
    b,y,_ = revision(objects,right)
    for bad in (b"",spec,src,src+spec,expected+b"\0",expected[:-1]):
        assert not run(checker,data=part(a,x)+part(b,y)+bad,status=2)
    print("PASS third path and 6 false reports refused")
    # A commit with the approved tree need not be a child of the old commit.
    independent = stage(new)
    assert independent != right
    challenge(left,independent,True)
    assert compare(left,independent)==expected
    print("PASS unrelated root with approved contents accepted")
    path = Path(objects)/right[:2].decode()/right[2:].decode()
    path.unlink()
    assert not report(left,right,2)
    print("PASS missing child commit emits no partial output")
