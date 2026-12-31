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
driver = Path("lookup.py").resolve()
binary = driver.with_name("candidate")


def call(root,*args,data=b"",status=0):
    p = subprocess.run(args,cwd=root,input=data,capture_output=True,timeout=30)
    assert p.returncode == status, (args,p.returncode,p.stderr[:200])
    if status:
        assert not p.stdout
    return p.stdout


def git(root,*args,data=b""):
    return call(root,"/git/git",*args,data=data)


from lookup import select


def show(path, status=0):
    old = index.read_bytes()
    out = call(repo,sys.executable,driver,"--git-dir",".git","show",b":"+path,"--",status=status)
    assert index.read_bytes() == old
    return out


def compare(path, data):
    row = git(repo,"--literal-pathspecs","ls-files","--stage","-z","--",path)
    oid = select(index.read_bytes(),path)
    assert row == b"100644 "+oid+b" 0\t"+path+b"\0"
    assert show(path) == git(repo,"show",b":"+path,"--") == data


with tempfile.TemporaryDirectory() as tmp:
    repo = Path(tmp)
    git(repo,"init","-q","--template=","--object-format=sha1")
    index = repo / ".git/index"
    paths = [b"a",b"a.c",b"ab",b"dir/name",b"dir/name.ext",b"dir/\xff\t\n",b"with:colon",b"[x]",b"empty"]
    for n,path in enumerate(paths):
        f = repo / os.fsdecode(path)
        f.parent.mkdir(exist_ok=True)
        f.write_bytes(bytes([n,0,255]) if n<8 else b"")
    git(repo,"add","--all")
    for path in paths:
        compare(path,(repo/os.fsdecode(path)).read_bytes())
    print("PASS 9 staged IDs and bodies match Git including raw and empty files")
    f = repo/"a"
    f.write_bytes(b"staged"*1666+b"end")
    git(repo,"add","--","a")
    f.write_bytes(b"later edit")
    compare(b"a",b"staged"*1666+b"end")
    f.unlink()
    compare(b"a",b"staged"*1666+b"end")
    print("PASS 9999 staged bytes survive later edits and deletion")
    for path in [b"A",b"dir",b"dir/nam",b"absent"]:
        assert select(index.read_bytes(),path) is None
        call(repo,"/git/git","show",b":"+path,"--",status=128)
        show(path,2)
    for path in [b"",b"/a",b"../a",b"dir//name",b"0:a",b"1:a",b"3:a"]:
        show(path,2)
    print("PASS 4 missing paths and 7 unsupported queries refused")
    old = index.read_bytes()
    index.write_bytes(old[:-1]+bytes([old[-1]^1]))
    show(b"a",2)
    index.write_bytes(old)
    tree = git(repo,"write-tree").strip()
    large = git(repo,"hash-object","-w","--stdin",data=b"x"*10000).strip()
    for bad in [tree,large,b"1"*40]:
        git(repo,"update-index","--add","--cacheinfo",b"100644,"+bad+b",a")
        show(b"a",2)
    git(repo,"update-index","--force-remove","a")
    git(repo,"update-index","--index-info",data=b"100644 "+large+b" 2\ta\n")
    show(b"a",2)
    print("PASS checksum, tree, oversize, missing blob and conflict refused")
