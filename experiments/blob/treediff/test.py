"""Compare whole-tree diff reports against Git in a disposable repository."""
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
    p = subprocess.run(args,input=data,env=env,capture_output=True,timeout=180)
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


def args(n):
    return ["diff","--name-status","-z","--no-renames",f"HEAD~{n}","HEAD"]


def compare(n):
    result = run(sys.executable,driver,*args(n))
    assert result == git(*args(n)), result
    return result


def row(a,b,c,p):
    return bytes([len(a),len(b),c])+len(p).to_bytes(2,"big")+a+b+p


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    os.chdir(root)
    git("init","-q","--template=","--object-format=sha1","-b","main","repo")
    os.chdir(root/"repo")
    a,b,z = [git("hash-object","-w","--stdin",data=x).strip() for x in (b"a",b"b",b"\0z")]
    raw = b"dir/:\t\xff\n"
    base = commit(make([]))
    first = commit(make([(a,b"a"),(a,b"a.c"),(b,b"gone"),(a,raw)]),base)
    side = commit(make([(b,raw)]),base)
    merge = commit(make([(b,b"a/b"),(a,b"a.c"),(b,raw),(z,b"z")]),first,side)
    git("update-ref","refs/heads/main",merge)
    Path("z").write_bytes(b"staged")
    git("add","z")
    Path("z").write_bytes(b"later")
    index = Path(".git/index").read_bytes()
    assert compare(1) == b"D\0a\0A\0a/b\0M\0"+raw+b"\0D\0gone\0A\0z\0"
    assert compare(0) == b""
    assert compare(2)
    assert Path(".git/index").read_bytes() == index and Path("z").read_bytes() == b"later"
    print("PASS mixed, clean and empty-base reports agree with Git")
    print("PASS file to directory, raw names and later edits")
    obj = Path(".git/objects")/z[:2].decode()/z[2:].decode()
    saved = obj.read_bytes()
    obj.unlink()
    run(sys.executable,driver,*args(1),status=128)
    obj.write_bytes(b"bad")
    run(sys.executable,driver,*args(1),status=128)
    obj.write_bytes(saved)
    print("PASS missing or damaged last blob emits no partial rows")
    git("update-ref","--no-deref","HEAD",first)
    assert compare(1)
    run(sys.executable,driver,*args(2),status=128)
    git(*args(2),status=128)
    print("PASS detached comparison and past-root exit 128 match Git")
    valid = row(a,b,77,b"a")
    for bad in [valid, row(a,b,65,b"z"),row(b,b,77,b"z"),row(b"",b,68,b"z"),
                row(a,b"",0,b"z"),row(a,b,77,b"z//b"),row(a[:-1],b,77,b"z"),valid[:-1]]:
        run(binary,data=valid+bad,status=2)
    paths = [b"/".join([b"x"*255]*15+[b"y"*251+b"%03d"%i]) for i in range(256)]
    packet = b"".join(row(a,b,77,p) for p in paths)
    output = run(binary,data=packet)
    assert output == b"".join(b"M\0"+p+b"\0" for p in paths) and len(output)==1048832
    run(binary,data=packet+row(a,b,77,b"z"),status=2)
    print("PASS 256 maximum paths, 1048832 output bytes and 9 invalid lists")
