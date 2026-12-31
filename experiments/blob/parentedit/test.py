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
    baseline = here.parent/"commitedit/candidate"

    def challenge(x,y,parents):
        graph = git("rev-list","--parents","-1",y).split()
        assert graph == [y,*parents]
        diff = git("diff","--no-renames","--name-status","-z",x,y,"--")
        assert diff == expected
        a,u,_ = revision(objects,x)
        b,v,_ = revision(objects,y)
        data = part(a,u)+part(b,v)+diff
        assert not run(baseline,data=data)
        assert not run(checker,data=data,status=0 if graph[1:]==[x] else 2)
        return data

    approved = challenge(left,right,[left])
    print("PASS approved single parent and both version edits match Git")
    before = git("rev-parse",left+b"^{tree}").strip()
    after = git("rev-parse",right+b"^{tree}").strip()
    other = git("commit-tree",before,"-m","different root").strip()
    assert left != other
    challenge(left,commit(after),[])
    challenge(left,commit(after,other),[other])
    print("PASS root and wrong parent with identical files pass M101 and fail M102")
    challenge(left,commit(after,left,other),[left,other])
    challenge(left,commit(after,other,left),[other,left])
    print("PASS both merge orders pass M101 and fail M102")
    middle = commit(before,left)
    child = commit(after,middle)
    challenge(left,child,[middle])
    challenge(middle,child,[middle])
    print("PASS grandchild refused, same commit accepted from its direct parent")
    assert not report(right,left,2)
    for bad in (approved[:-1],approved+b"!",approved[:-len(expected)]+src+spec):
        assert not run(checker,data=bad,status=2)
    altered = stage({**new,b"src/lib.rt":new[b"src/lib.rt"]+b"!"},left)
    assert git("diff","--no-renames","--name-status","-z",left,altered,"--")==expected
    assert not report(left,altered,2)
    print("PASS reversal, extra edit and three false reports refused")
    path = Path(objects)/right[:2].decode()/right[2:].decode()
    path.unlink()
    assert not report(left,right,2)
    print("PASS missing child commit emits no partial output")
