"""Check literal index deletion in a private repository."""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile

from remove import remove

for k in list(os.environ):
    if k.startswith("GIT_"):
        del os.environ[k]


def git(*args, data=b"", alternate=None):
    env = dict(os.environ,GIT_INDEX_VERSION="2")
    if alternate:
        env["GIT_INDEX_FILE"] = str(alternate)
    return subprocess.run(["/git/git",*args],input=data,capture_output=True,
                          env=env,check=True,timeout=30).stdout



def check(path, absent=False):
    old = index.read_bytes()
    oracle.write_bytes(old)
    git("update-index","--force-remove","--",path,alternate=oracle)
    subprocess.run(["python3",driver,"update-index","--force-remove","--",path],check=True)
    assert not lock.exists()
    if absent:
        assert index.read_bytes() == old
    actual = git("ls-files","--stage","-z")
    assert actual == git("ls-files","--stage","-z",alternate=oracle)
    clone.write_bytes(index.read_bytes())
    assert git("write-tree",alternate=clone) == git("write-tree",alternate=oracle)
    assert Path("a").read_bytes() == b"unstaged"


def reject(expected,path):
    old = index.read_bytes()
    try:
        remove(".git",expected,path)
    except (ValueError,OSError,subprocess.CalledProcessError):
        assert index.read_bytes() == old
        return
    raise AssertionError(path)


driver = Path(__file__).resolve().with_name("remove.py")
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    oracle,clone = root/"oracle",root/"clone"
    os.chdir(root)
    git("init","-q","--object-format=sha1")
    index,lock = Path(".git/index"),Path(".git/index.lock")
    Path("a").write_bytes(b"staged")
    git("add","a")
    stale = index.read_bytes()
    Path("a").write_bytes(b"unstaged")
    oid = git("hash-object","-w","--stdin",data=b"sibling").strip()
    names = [b"a.c",b"d/\xff\t",b"z"]
    git("update-index","-z","--index-info",data=b"".join(
        b"100644 "+oid+b"\t"+p+b"\0" for p in names))
    git("write-tree")
    check(b"missing",True)
    print("PASS absent target preserves exact index including TREE")
    for p in [b"a",b"missing"]:
        reject(stale,p)
        lock.write_bytes(b"foreign")
        reject(index.read_bytes(),p)
        assert lock.read_bytes() == b"foreign"
        lock.unlink()
    for p in [b"",b"../x",b".git/config",b"a//b",b"a\0b",b"x"*4095]:
        reject(index.read_bytes(),p)
    damaged = index.read_bytes()[:-1]+bytes([index.read_bytes()[-1]^1])
    index.write_bytes(damaged)
    reject(damaged,b"a")
    index.write_bytes(oracle.read_bytes())
    assert not lock.exists()
    print("PASS stale and locked changes and no-ops, 6 bad paths and bad checksum refused")
    for p in [names[1],b"a",b"z",b"a.c"]:
        check(p)
    assert not git("ls-files","-z")
    check(b"a",True)
    print("PASS nested raw name, prefix sibling, last and sole entry, empty index")
    git("update-index","-z","--index-info",data=b"".join(
        b"100644 "+oid+b"\tf%d\0"%i for i in range(128)))
    check(b"f64")
    assert git("ls-files","-z").count(b"\0")==127
    print("PASS 7 Git stage listings and tree IDs through 128 entries, worktree intact")
