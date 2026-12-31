"""Compare with independent Git indexes and object stores."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]
os.environ.update(GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL="/dev/null",GIT_INDEX_VERSION="2")
driver = Path("export.py").resolve()
binary = driver.with_name("candidate")


def call(root,*args,data=b"",status=0):
    p = subprocess.run(args,cwd=root,input=data,capture_output=True,timeout=30)
    assert p.returncode == status, (args,p.returncode,p.stderr[:200])
    if status:
        assert not p.stdout
    return p.stdout


def git(root,*args,data=b""):
    return call(root,"/git/git",*args,data=data)


os.environ["GIT_EXEC_PATH"] = "/git"
from export import packet
flags = ["checkout-index","--prefix=out/","--all"]


def setup(repo,files):
    repo.mkdir()
    git(repo,"init","-q","--template=","--object-format=sha1")
    git(repo,"read-tree","--empty")
    for path,data in files.items():
        f = repo/os.fsdecode(path)
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_bytes(data)
    if files:
        git(repo,"add","--all")
        (repo/os.fsdecode(next(iter(files)))).write_bytes(b"later")
    (repo/"untracked").write_bytes(b"not staged")


def contents(repo):
    out = repo/"out"
    return {os.fsencode(p.relative_to(out)):p.read_bytes()
            for p in out.rglob("*") if p.is_file()}


def export_all(repo,status=0):
    index = repo/".git/index"
    old = index.read_bytes()
    result = call(repo,sys.executable,driver,*flags,status=status)
    assert old == index.read_bytes()
    return result


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    files = {b"a.c":b"",b"a/one":b"same",b"a/two":b"same",b"a/d/:\xff":bytes(range(256)),
             b"src/lib.rt":Path("src/lib.rt").read_bytes(),b"z":b"x"*9999}
    for i,items in enumerate([{}, {b"x":b"single"},files]):
        ours,oracle = (root/(s+str(i)) for s in ("ours","git"))
        for repo in (ours,oracle):
            setup(repo,items)
        assert export_all(ours) == git(oracle,*flags) == b""
        assert contents(ours) == contents(oracle) == items
        assert (ours/"out").exists() == (oracle/"out").exists() == bool(items)
        if items:
            assert (ours/os.fsdecode(next(iter(items)))).read_bytes() == b"later"
    print("PASS 3 Git exports with 0, 1 and 6 files, shared directories and raw names")
    export_all(ours,1)
    assert contents(ours) == files
    repo = root/"faults"
    setup(repo,files)
    out = repo/"out"
    out.symlink_to(root,target_is_directory=True)
    export_all(repo,1)
    assert out.is_symlink() and not (root/"a.c").exists()
    out.unlink()
    oid = git(repo,"rev-parse",":z").strip().decode()
    obj = repo/".git/objects"/oid[:2]/oid[2:]
    obj.write_bytes(b"bad")
    export_all(repo,1)
    assert not out.exists()
    print("PASS existing root and symlink preserved, damaged final blob leaves no output")
    def check(xs,ys,status=2):
        call(repo,binary,data=packet(xs)+packet(ys),status=status)
    def targets(xs):
        return [(i,b"out/"+p) for i,p in xs]
    a,b = b"a"*20,b"b"*20
    xs = [(a,b"a"),(b,b"b")]
    ys = targets(xs)
    for plan in [ys[:1],ys+ys[:1],ys[::-1],[(b,b"out/a"),ys[1]],
                 [(a,b"out/b"),ys[1]],[(a,b"bad/a"),ys[1]]]:
        check(xs,plan)
    for invalid in [xs[::-1],xs+xs[1:],[(a,b"a"),(b,b"a.c"),(a,b"a/b")],[(a,b"d/.git/f")]]:
        check(invalid,targets(invalid))
    cap = [(a,str(n).zfill(3).encode()) for n in range(129)]
    check(cap[:-1],targets(cap[:-1]),0)
    check(cap,targets(cap))
    print("PASS 128 planned entries accepted, 11 altered or invalid plans refused")
