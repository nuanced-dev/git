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
flags = ["checkout-index","--prefix=out/","--"]


def setup(repo,path,data):
    repo.mkdir()
    git(repo,"init","-q","--template=","--object-format=sha1")
    f = repo/os.fsdecode(path)
    f.parent.mkdir(parents=True,exist_ok=True)
    f.write_bytes(data)
    git(repo,"add","--all")
    f.write_bytes(b"later edit")


def export(repo,path,status=0):
    index = repo/".git/index"
    before = index.read_bytes()
    result = call(repo,sys.executable,driver,*flags,path,status=status)
    assert index.read_bytes() == before
    return result


fixtures = [(b"empty",b""),(b"dir/:\xff\t\n",bytes(range(256))),(b"[x]",b"binary\0"),
            (b"src/lib.rt",Path("src/lib.rt").read_bytes()),(b"a/"*15+b"b",b"x"*9999)]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for i,(path,data) in enumerate(fixtures):
        ours,oracle = (root/(s+str(i)) for s in ("ours","git"))
        for repo in (ours,oracle):
            setup(repo,path,data)
        assert export(ours,path) == git(oracle,*flags,path) == b""
        for repo in (ours,oracle):
            target = repo/"out"/os.fsdecode(path)
            assert target.read_bytes() == data and target.is_file() and not target.is_symlink()
            assert not target.stat().st_mode & 0o111
            assert (repo/os.fsdecode(path)).read_bytes() == b"later edit"
        export(ours,path,1)
        assert (ours/"out"/os.fsdecode(path)).read_bytes() == data
    print("PASS 5 Git exports including proof source, binary names, depth 16 and 9999 bytes")
    print("PASS index and later edits unchanged, 5 existing output trees refused")
    repo = root/"faults"
    setup(repo,b"file",b"original")
    out = repo/"out"
    out.symlink_to(root,target_is_directory=True)
    export(repo,b"file",1)
    assert out.is_symlink() and not (root/"file").exists()
    out.unlink()
    out.write_bytes(b"owned")
    export(repo,b"file",1)
    assert out.read_bytes() == b"owned"
    out.unlink()
    for p in (b"",b"/a",b".",b"a/..",b"x/.git/config",b".git",b"dir//a",b"a/",
              b"a"*256,b"d/"*16+b"x",b"a\0b"):
        call(repo,binary,data=len(p).to_bytes(2,"big")+p,status=2)
    call(repo,binary,data=b"\0\1a"+b"x"*10000,status=2)
    print("PASS symlink and regular destinations preserved, 12 bad inputs refused")
    export(repo,b"absent",1)
    call(repo,"/git/git",*flags,b"absent",status=1)
    oid = git(repo,"rev-parse",":file").strip().decode()
    obj = repo/".git/objects"/oid[:2]/oid[2:]
    obj.unlink()
    export(repo,b"file",1)
    obj.write_bytes(b"broken")
    export(repo,b"file",1)
    tree = git(repo,"mktree").strip()
    git(repo,"update-index","--cacheinfo",b"100644,"+tree+b",file")
    export(repo,b"file",1)
    assert not out.exists()
    print("PASS absent entry, missing, corrupt and wrong-type targets leave no output")
