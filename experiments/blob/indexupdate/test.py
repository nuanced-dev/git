"""Compare incremental staging with Git in disposable directories."""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile

from update import update

for k in list(os.environ):
    if k.startswith("GIT_"):
        del os.environ[k]


def git(*args, data=b"", alternate=None):
    env = dict(os.environ,GIT_INDEX_VERSION="2")
    if alternate:
        env["GIT_INDEX_FILE"] = str(alternate)
    return subprocess.run(["/git/git",*args],input=data,capture_output=True,
                          env=env,check=True,timeout=30).stdout


def check(label, path, oid):
    old = index.read_bytes() if index.exists() else None
    if old is not None:
        oracle.write_bytes(old)
    elif oracle.exists():
        oracle.unlink()
    git("update-index","--add","--cacheinfo","100644",oid.hex(),path,alternate=oracle)
    action = update(directory,old,oid,path)
    assert not lock.exists()
    actual = git("ls-files","--stage","-z")
    assert actual == git("ls-files","--stage","-z",alternate=oracle)
    clone.write_bytes(index.read_bytes())
    tree = git("write-tree",alternate=clone)
    assert tree == git("write-tree",alternate=oracle)
    print(f"{label:15} {actual.count(bytes(1)):3} paths  {action.decode():9}  tree {tree[:12].decode()}")


def reject(path, oid, expected=None):
    old = index.read_bytes()
    try:
        update(directory,old if expected is None else expected,oid,path)
    except (ValueError,subprocess.CalledProcessError):
        assert index.read_bytes() == old and not lock.exists()
        return
    raise AssertionError(path)


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    oracle,clone = root/"oracle",root/"clone"
    (root/"repo").mkdir()
    os.chdir(root/"repo")
    git("init","-q","--object-format=sha1")
    directory = Path(".git")
    index,lock = directory/"index",directory/"index.lock"
    a,b = [bytes.fromhex(git("hash-object","-w","--stdin",data=x).decode())
           for x in (b"one",b"two")]
    check("create",b"mid",a)
    check("prepend",b"a",b)
    check("append",b"z",a)
    check("insert",b"d/\xff\t",a)
    check("replace",b"mid",b)
    check("repeat",b"mid",b)
    stale = index.read_bytes()
    Path("other").write_bytes(b"staged")
    git("add","other")
    Path("other").write_bytes(b"unstaged")
    git("write-tree")
    assert b"TREE" in index.read_bytes()
    reject(b"z",b,stale)
    check("preserve",b"z",b)
    assert git("show",":other") == b"staged"
    print("PASS stale change rejected and unrelated staged content preserved")
    reject(b"a/b",b)
    reject(b"d",a)
    reject(b".git/x",a)
    reject(b"file",bytes(20))
    print("PASS both conflict directions, .git and null ID refused")
    good = index.read_bytes()
    for ext in (b"REUC"+bytes(4),b"TREE"+bytes(4)+b"TEST"+bytes(4)):
        raw = good[:-20]+ext
        index.write_bytes(raw+hashlib.sha1(raw).digest())
        reject(b"z",a)
    index.write_bytes(good[:-1]+bytes([good[-1]^1]))
    reject(b"z",a)
    print("PASS non-cache extensions and damaged checksum left intact")
    index.unlink()
    git("update-index","-z","--index-info",
        data=b"".join(b"100644 "+a.hex().encode()+b"\t%03d\0"%n for n in range(128)))
    check("at capacity",b"064",b)
    reject(b"129",a)
    print("PASS replace at 128 paths and reject path 129")
