"""Compare literal historical diff rows against Git in a disposable repository."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]
os.environ.update(GIT_EXEC_PATH="/git",GIT_CONFIG_NOSYSTEM="1",
                  GIT_CONFIG_GLOBAL="/dev/null",GIT_INDEX_VERSION="2")
driver = Path("diff.py").resolve()
binary = driver.with_name("candidate")


def run(*args,data=b"",status=0,idx=None):
    env = os.environ.copy()
    if idx:
        env["GIT_INDEX_FILE"] = str(idx)
    p = subprocess.run(args,input=data,env=env,capture_output=True,timeout=60)
    assert p.returncode == status, (args,p.returncode,p.stderr[:150])
    if status:
        assert not p.stdout
    return p.stdout


def git(*args,**kw):
    return run("/git/git",*args,**kw)


def make(files):
    if not files:
        return git("hash-object","-w","-t","tree","--stdin").strip()
    scratch = root/"scratch"
    scratch.unlink(missing_ok=True)
    data = b"".join(b"100644 "+oid+b"\t"+path+b"\0" for oid,path in files)
    git("update-index","-z","--index-info",idx=scratch,data=data)
    return git("write-tree",idx=scratch).strip()


for role in ("AUTHOR","COMMITTER"):
    for key,value in (("NAME","Test"),("EMAIL","test@example.org"),("DATE","1117148400 +0000")):
        os.environ[f"GIT_{role}_{key}"] = value


def commit(tree,*parents):
    args = [arg for p in parents for arg in ("-p",p)]
    return git("commit-tree",tree,*args,"-m","fixture").strip()


flags = ["--literal-pathspecs","diff","--name-status","-z","--no-renames"]


def args(n,path):
    return [*flags,f"HEAD~{n}","HEAD","--",path]


def compare(n,path,code):
    request = args(n,path)
    result = run(sys.executable,driver,*request)
    assert result == git(*request) == (code+b"\0"+path+b"\0" if code else b"")


def reject(n,path):
    run(sys.executable,driver,*args(n,path),status=128)


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    os.chdir(root)
    git("init","-q","--template=","--object-format=sha1","-b","main","repo")
    os.chdir(root/"repo")
    reject(0,b"a")
    a,b = [git("hash-object","-w","--stdin",data=x).strip() for x in (b"first",b"\0last")]
    raw = b"dir/:\t\xff\n"
    base = commit(make([(b,b"keep")]))
    first = commit(make([(a,b"gone"),(b,b"keep"),(a,raw)]),base)
    side = commit(make([(b,raw)]),base)
    merge = commit(make([(b,b"keep"),(b,raw),(a,b"*")]),first,side)
    git("update-ref","refs/heads/main",merge)
    Path("dir").mkdir()
    file = Path(os.fsdecode(raw))
    file.write_bytes(b"later staged")
    git("--literal-pathspecs","add","--",raw)
    file.write_bytes(b"later unstaged")
    index = Path(".git/index").read_bytes()
    for path,code in [(raw,b"M"),(b"*",b"A"),(b"gone",b"D"),(b"keep",b""),(b"absent",b"")]:
        compare(1,path,code)
    compare(0,raw,b"")
    compare(2,raw,b"A")
    assert Path(".git/index").read_bytes() == index and file.read_bytes() == b"later unstaged"
    print("PASS 7 Git comparisons including A, D, M and both clean cases")
    print("PASS raw names preserved, staged and unstaged edits ignored")
    reject(3,raw)
    git(*args(3,raw),status=128)
    for n,path in [(32,raw),("01",raw),(1,b"dir"),(1,b"a//b"),(1,b"../keep")]:
        reject(n,path)
    for oid in (first,b):
        obj = Path(".git/objects")/oid[:2].decode()/oid[2:].decode()
        saved = obj.read_bytes()
        obj.unlink()
        reject(1,raw)
        obj.write_bytes(b"damaged")
        reject(1,raw)
        obj.write_bytes(saved)
    print("PASS past-root exit 128 matches Git, unsupported and damaged reads refused")
    git("update-ref","--no-deref","HEAD",first)
    compare(1,b"gone",b"A")
    print("PASS detached HEAD matches Git")
    p = b"/".join([b"x"*255]*15+[b"y"*254])
    assert len(p) == 4094
    assert run(binary,data=bytes([0,40])+a+p) == b"A\0"+p+b"\0"
    for data in (b"",bytes([39,0])+a,bytes([0,41])+a+b"ab",bytes(2)+p+b"x",
                 bytes(2)+b"a\0b",bytes(2)+b"x/"*16+b"x"):
        run(binary,data=data,status=2)
    print("PASS 4094-byte path and six malformed inputs")
