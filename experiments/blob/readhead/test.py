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
driver = Path("import_head.py").resolve()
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


def invoke(status=0):
    out = run(sys.executable,driver,"read-tree","HEAD",status=status)
    assert Path("a").read_bytes() == b"later" and not Path("dir").exists()
    return out


def check(oid,tree,detached=False):
    if detached:
        git("update-ref","--no-deref","HEAD",oid)
    else:
        git("update-ref","refs/heads/main",oid)
    oracle = root/"oracle"
    oracle.unlink(missing_ok=True)
    assert invoke() == git("read-tree","HEAD",idx=oracle) == b""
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
    run("/git/git","read-tree","HEAD",status=128)
    assert not index.exists()
    a,b = [git("hash-object","-w","--stdin",data=x).strip() for x in (b"first",b"\0last")]
    empty,left,right,both = make([]),make([(a,b"a")]),make([(b,b"a")]),make([(a,b"a"),(b,b"dir/:\xff")])
    base = commit(empty)
    x,y = commit(left,base),commit(right,base)
    merge = commit(both,x,y)
    check(base,empty)
    check(x,left)
    check(merge,both)
    check(y,right,True)
    print("PASS 4 Git listings and tree IDs for root, child, merge and detached HEAD")
    print("PASS unborn HEAD matches exit 128, worktree edits and existing indexes preserved")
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
    raw = zlib.decompress(obj(merge).read_bytes())
    good = packet(raw)
    assert run(binary,data=good) == both
    # A supplied digest is trusted by the kernel. The host must recompute it.
    changed = raw[:-1]+b"!"
    assert run(binary,data=good[:121]+changed) == both
    run(binary,data=good[:81]+packet(changed)[81:],status=2)
    saved = obj(y).read_bytes()
    obj(y).write_bytes(zlib.compress(changed))
    invoke(128)
    assert not index.exists()
    obj(y).write_bytes(saved)
    print("PASS stale digest assumption reproduced, host refuses substituted commit")
    for pos in (0,42,81,121):
        bad = bytearray(good)
        bad[pos] ^= 1
        run(binary,data=bad,status=2)
    for raw in (b"commit 3\0bad",b"blob 0\0",b"tree 0\0",raw+b"x"):
        run(binary,data=packet(raw),status=2)
    print("PASS merge selects its own tree, 9 damaged or wrong-type packets refused")
