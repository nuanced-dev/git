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
    assert compare(right,left)==expected and compare(left,left)==b""
    print("PASS both M92 revisions match Git in either order and against self")
    third = stage({b"main.rs":new[b"main.rs"]+b"!"},right)
    assert compare(left,third)==b"M\0main.rs\0"+expected
    assert compare(right,third)==b"M\0main.rs\0"
    a,x,_ = revision(objects,left)
    b,y,_ = revision(objects,right)
    c,z,_ = revision(objects,third)
    valid = part(a,x)+part(b,y)
    for bad in (b"",src,spec,src+spec,expected+src,expected[:-1],expected+b"\0",
                expected.replace(b"M",b"A"),b"M\0main.rs\0"+expected):
        assert not run(checker,data=valid+bad,status=2)
    assert not run(checker,data=part(a,x)+part(c,z)+expected,status=2)
    print("PASS 9 false reports and a hidden third file refused")
    # Replace only the proposed body, leaving its loose frame intact.
    def change(data):
        body = new[b"main.rs"]
        assert data.count(body)==2
        return data.replace(body,b"!"+body[1:],1)
    for bad in (part(a,change(x))+part(b,change(y)),part(a,y)+part(b,x),
                part(a,x)+part(b,z),part(a,z)+part(b,y)):
        assert not run(checker,data=bad+expected,status=2)
    print("PASS identical hidden edits and 3 complete snapshot swaps refused")
    extra = stage({b"raw/\xff\t":b""},third)
    assert not report(third,extra,2) and not report(extra,third,2)
    binary = stage({b"raw/\xff\t":bytes(range(256))},extra)
    assert compare(extra,binary)==b"M\0raw/\xff\t\0"
    print("PASS binary modification matches Git, additions and deletions refused")
    path = Path(objects)/binary[:2].decode()/binary[2:].decode()
    path.unlink()
    assert not report(extra,binary,2)
    print("PASS missing second commit emits no partial report")
