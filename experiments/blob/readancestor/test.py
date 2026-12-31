"""Compare independent indexes sharing a disposable object store."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import hashlib
import zlib

for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]
os.environ.update(GIT_EXEC_PATH="/git",GIT_CONFIG_NOSYSTEM="1",
                  GIT_CONFIG_GLOBAL="/dev/null",GIT_INDEX_VERSION="2")
driver = Path("recover.py").resolve()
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


def invoke(status=0,selector="HEAD~0"):
    out = run(sys.executable,driver,"read-tree",selector,status=status)
    assert Path("a").read_bytes() == b"later" and not Path("dir").exists()
    return out


def check(oid,tree,n,detached=False):
    selector = f"HEAD~{n}"
    if detached:
        git("update-ref","--no-deref","HEAD",oid)
    else:
        git("update-ref","refs/heads/main",oid)
    oracle = root/"oracle"
    oracle.unlink(missing_ok=True)
    assert invoke(selector=selector) == git("read-tree",selector,idx=oracle) == b""
    assert git("ls-files","--stage","-z") == git("ls-files","--stage","-z",idx=oracle)
    old = index.read_bytes()
    invoke(128)
    assert index.read_bytes() == old
    assert git("write-tree").strip() == git("write-tree",idx=oracle).strip() == tree
    index.unlink()


def obj(oid):
    return Path(".git/objects")/oid[:2].decode()/oid[2:].decode()


def packet(raw):
    oid = hashlib.sha1(raw).hexdigest().encode()
    return oid+oid[:2]+b"/"+oid[2:]+oid+raw


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    os.chdir(root)
    git("init","-q","--template=","--object-format=sha1","-b","main","repo")
    os.chdir(root/"repo")
    index,lock = Path(".git/index"),Path(".git/index.lock")
    Path("a").write_bytes(b"later")
    invoke(128)
    git("read-tree","HEAD~0",status=128)
    assert not index.exists()
    a,b = [git("hash-object","-w","--stdin",data=x).strip() for x in (b"first",b"\0last")]
    empty,left,right,both = make([]),make([(a,b"a")]),make([(b,b"a")]),make([(a,b"a"),(b,b"dir/:\xff")])
    base = commit(empty)
    x,y = commit(left,base),commit(right,base)
    merge = commit(both,x,y)
    check(base,empty,0)
    check(merge,both,0)
    check(merge,left,1)
    check(merge,empty,2)
    check(y,right,0,True)
    check(y,empty,1,True)
    print("PASS 6 Git listings and tree IDs across attached, merge and detached histories")
    invoke(128,"HEAD~2")
    git("read-tree","HEAD~2",status=128)
    for selector in ("HEAD~01","HEAD~32","HEAD~-1","HEAD^2","HEAD~1:x","HEAD"):
        invoke(128,selector)
    assert not index.exists()
    print("PASS unborn and past-root exit 128 match Git, six unsupported selectors refused")
    lock.write_bytes(b"held")
    invoke(128)
    assert lock.read_bytes() == b"held" and not index.exists()
    lock.unlink()
    for oid in (y,right,b):
        file = obj(oid)
        saved = file.read_bytes()
        file.unlink()
        invoke(128)
        file.write_bytes(b"damaged")
        invoke(128)
        file.write_bytes(saved)
        assert not index.exists() and not lock.exists()
    print("PASS lock preserved, missing and corrupt commits, trees and blobs leave no index")
    def entry(oid):
        body = git("cat-file","commit",oid)
        return oid+len(body).to_bytes(2,"big")+body

    def frame(oid):
        return packet(zlib.decompress(obj(oid).read_bytes()))

    start = bytes([1])+merge+entry(merge)
    good = start+entry(x)+frame(x)
    assert run(binary,data=good) == left
    for bad in (start+entry(x)+frame(y),start+entry(y)+frame(y),
                start+entry(x)+frame(merge),good[:-1],good+b"x",
                bytes([0])+good[1:],bytes([32])+good[1:],bytes([1])+x+good[41:]):
        run(binary,data=bad,status=2)
    print("PASS 8 packet challenges include a valid second-parent frame substitution")
    git("update-ref","--no-deref","HEAD",merge)
    saved = obj(x).read_bytes()
    obj(x).unlink()
    invoke(128,"HEAD~1")
    obj(x).write_bytes(obj(y).read_bytes())
    invoke(128,"HEAD~1")
    obj(x).write_bytes(saved)
    assert not index.exists() and not lock.exists()
    print("PASS missing and substituted first parent leave the index absent")
