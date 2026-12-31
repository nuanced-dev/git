"""Stage raw files in two disposable repositories, with Git as the oracle."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

import add
from looseread.read import read

for k in list(os.environ):
    if k.startswith("GIT_"):
        del os.environ[k]
os.environ.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null", GIT_INDEX_VERSION="2")
driver = Path("add.py").resolve()
source = driver.with_name("lib.rt").read_bytes()


def git(root, *args):
    return subprocess.run(["/git/git",*args],cwd=root,capture_output=True,
                          check=True,timeout=30).stdout


def put(root, path, data):
    file = root/os.fsdecode(path)
    file.parent.mkdir(exist_ok=True,parents=True)
    file.write_bytes(data)
    file.chmod(0o644)


def invoke(path, status):
    p = subprocess.run([sys.executable,driver,"add","--",path],cwd=repo,
                       capture_output=True,timeout=30)
    assert p.returncode == status and not p.stdout, (path,p.returncode,p.stderr)


def compare(label,path,data):
    for root in (repo,oracle):
        put(root,path,data)
    git(oracle,"--literal-pathspecs","add","--",path)
    invoke(path,0)
    listing = git(repo,"ls-files","--stage","-z")
    assert listing == git(oracle,"ls-files","--stage","-z")
    row = next(r for r in listing.split(b"\0") if r.partition(b"\t")[2] == path)
    oid = row.partition(b"\t")[0].split()[1]
    assert read(repo/".git/objects",oid) == (b"blob",data)
    assert git(repo,"cat-file","blob",oid) == data
    tree = git(repo,"write-tree")
    assert tree == git(oracle,"write-tree")
    print(f"{label:14} {len(data):4} bytes  blob {oid[:12].decode()}  tree {tree[:12].decode()}")


with tempfile.TemporaryDirectory() as tmp:
    repo,oracle = Path(tmp)/"candidate",Path(tmp)/"oracle"
    for root in (repo,oracle):
        root.mkdir()
        git(root,"init","-q","--object-format=sha1")
    index,lock = repo/".git/index",repo/".git/index.lock"
    compare("empty",b"empty",b"")
    compare("proof source",b"addfile/src/lib.rt",source)
    compare("binary",b"d/\xff\t\n",bytes(range(256)))
    compare("limit",b"limit",b"x"*9999)
    compare("literal",b":(glob)*",b"literal")
    compare("dash",b"-A",b"data")
    for root in (repo,oracle):
        put(root,b"empty",b"unstaged")
    compare("replace",b"-A",b"replacement")
    compare("retry",b"-A",b"replacement")
    assert git(repo,"show",":empty") == b""
    print("PASS 8 Git listings, blob bodies and tree IDs")
    print("PASS unrelated unstaged edit stayed out of the index")

    before = index.read_bytes()
    put(repo,b"big",bytes(10000))
    put(repo,b"exec",b"binary")
    (repo/"exec").chmod(0o755)
    (repo/"link").symlink_to("empty")
    (repo/"via").symlink_to("d")
    os.mkfifo(repo/"pipe")
    (repo/"nested/.git").mkdir(parents=True)
    put(repo,b"nested/file",b"hidden")
    for bad in (b"big",b"exec",b"d",b"link",b"via/\xff\t\n",b"pipe",b"nested/file",
                b".git/config",b"../oracle/empty",b"d//long",b"/absolute",b"missing"):
        invoke(bad,2)
        assert index.read_bytes() == before and not lock.exists()
    print("PASS 12 excluded paths, types and sizes preserved the index")

    (repo/"limit").unlink()
    put(repo,b"limit/child",b"child")
    invoke(b"limit/child",2)
    assert index.read_bytes() == before
    lock.write_bytes(b"foreign")
    invoke(b"empty",2)
    assert index.read_bytes() == before and lock.read_bytes() == b"foreign"
    lock.unlink()
    original = add.update

    def concurrent(root,expected,oid,path):
        git(repo,"update-index","--force-remove","--","-A")
        return original(root,expected,oid,path)

    with patch.object(add,"update",concurrent):
        try:
            add.add(repo,b"empty")
        except ValueError:
            pass
        else:
            raise AssertionError("stale index accepted")
    assert b"-A" not in git(repo,"ls-files","-z").split(b"\0")
    assert git(repo,"show",":empty") == b"" and not lock.exists()
    print("PASS path conflict, foreign lock and intervening Git update")
