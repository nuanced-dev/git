"""Export a recovered decoder in a disposable copy of the public source package."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zlib

here = Path(__file__).resolve().parent
tree = "411c67b884274da4d2c5e27aa34fe3b852918eab:blob/trees"
for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]
os.environ.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null",
                  GIT_INDEX_VERSION="2", GIT_EXEC_PATH="/git")
for role in ("AUTHOR","COMMITTER"):
    for key,value in (("NAME","Test"),("EMAIL","test@example.org"),("DATE","1117148400 +0000")):
        os.environ[f"GIT_{role}_{key}"] = value
isolated = dict(os.environ, PATH="/nonexistent")
del isolated["GIT_EXEC_PATH"]


def git(*args):
    return subprocess.run(["/git/git",*args],cwd=repo,check=True,
                          capture_output=True,timeout=30).stdout


def checkout(name, status=0):
    before = index.read_bytes()
    head = git("rev-parse","HEAD")
    args = ["checkout-index","--prefix=out/","--",name]
    r = subprocess.run([sys.executable,"-B",here/"export.py",*args],cwd=repo,
                       capture_output=True,env=isolated,timeout=60)
    assert (r.returncode,r.stdout)==(status,b""),(name,r.stderr)
    assert index.read_bytes()==before and git("rev-parse","HEAD")==head
    assert decoder.read_bytes()==working
    if not status:
        data = (repo/"out"/name).read_bytes()
        (repo/"out").rename(repo/"candidate-export")
        assert git(*args)==r.stdout and (repo/"out"/name).read_bytes()==data
        assert data==git("cat-file","blob",":"+name)
        print("MATCH",name,len(data),"bytes")
        return data


with tempfile.TemporaryDirectory() as tmp:
    repo = Path(tmp)
    git("init","-q","--template=","--object-format=sha1","-b","main")
    subprocess.run(["/git/git","unpack-objects","-q"],cwd=repo,
                   stdin=sys.stdin.buffer,check=True)
    git("read-tree","--reset","-u",tree)
    assert len(git("ls-files","-z").split(b"\0"))==15
    path = "src/lib.rt"
    decoder = repo/path
    index = repo/".git/index"
    original = decoder.read_bytes()
    edit = original+b"\n// local edit\n"
    assert len(original)==11268
    for body,msg in [(original,"Import tree decoder"),(edit,"Document the decoder"),
                     (original,"Restore decoder")]:
        decoder.write_bytes(body)
        git("add","--",path)
        git("commit","-q","-m",msg)
    working = b"uncommitted work\n"
    decoder.write_bytes(working)
    subprocess.run([sys.executable,"-B",here.parent/"largerestore/restore.py",
                    "--literal-pathspecs","restore","--source=HEAD~1","--staged","--",path],
                   cwd=repo,env=isolated,check=True,timeout=60)
    assert git("cat-file","blob","HEAD:"+path)==original
    assert git("cat-file","blob",":"+path)==edit
    print("HEAD",len(original),"bytes   index",len(edit),"bytes   working file",len(working),"bytes")
    oid = git("rev-parse",":"+path).strip().decode()
    obj = repo/".git/objects"/oid[:2]/oid[2:]
    saved = obj.read_bytes()
    obj.unlink()
    checkout(path,1)
    obj.write_bytes(zlib.compress(zlib.decompress(saved)[:-1]+b"!"))
    checkout(path,1)
    obj.unlink()
    obj.write_bytes(saved)
    checkout("missing",1)
    checkout("../escape",1)
    out = repo/"out"
    assert not out.exists()
    out.symlink_to(repo)
    checkout(path,1)
    assert out.is_symlink()
    out.unlink()
    print("PASS missing and altered blobs, absent path, traversal and symlink refused")
    assert checkout(path)==edit
    checkout(path,1)
    assert (out/path).read_bytes()==edit
    print("PASS existing export, index, HEAD and working edit preserved")
    for n in [0,9999,10000,99999,100000]:
        data = (bytes(range(256))*391)[:n]
        (repo/"sample").write_bytes(data)
        git("add","--","sample")
        (repo/"candidate-export").rename(repo/("candidate-"+str(n)))
        out.rename(repo/("git-"+str(n)))
        if n<100000:
            assert checkout("sample")==data
        else:
            checkout("sample",1)
            assert not out.exists()
            git("checkout-index","--prefix=out/","--","sample")
            assert (out/"sample").read_bytes()==data
    print("PASS Git exports 100000 bytes, candidate refuses without output")
