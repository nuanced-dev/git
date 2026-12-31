"""Export a recovered decoder in a disposable copy of the public source package."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zlib
from export import manifest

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


def checkout(status=0):
    before = index.read_bytes()
    head = git("rev-parse","HEAD")
    args = ["checkout-index","--prefix=out/","--all"]
    r = subprocess.run([sys.executable,"-B",here/"export.py",*args],cwd=repo,
                       capture_output=True,env=isolated,timeout=60)
    assert (r.returncode,r.stdout)==(status,b""),r.stderr
    assert index.read_bytes()==before and git("rev-parse","HEAD")==head
    assert decoder.read_bytes()==working


def files(root):
    return sorted((os.fsencode(f.relative_to(root)),f.read_bytes())
                  for f in root.rglob("*") if f.is_file())


def verify(xs,ys,want):
    r=subprocess.run([here/"candidate"],input=manifest(xs)+manifest(ys),capture_output=True)
    assert (r.returncode,r.stdout)==(want,b"")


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
    out = repo/"out"
    names = git("ls-files","-z").split(b"\0")[:-1]
    for name in (names[-1],b"src/lib.rt"):
        oid = git("rev-parse",":"+name.decode()).strip().decode()
        obj = repo/".git/objects"/oid[:2]/oid[2:]
        saved = obj.read_bytes()
        obj.unlink()
        obj.write_bytes(zlib.compress(zlib.decompress(saved)[:-1]+b"!"))
        checkout(1)
        assert not out.exists()
        obj.unlink()
        obj.write_bytes(saved)
        print("REFUSED altered",name.decode(),"before output")
    out.symlink_to(repo)
    checkout(1)
    assert out.is_symlink()
    out.unlink()
    checkout()
    data = files(out)
    checkout(1)
    assert data==files(out)
    out.rename(repo/"candidate-export")
    assert git("checkout-index","--prefix=out/","--all")==b""
    sources = [(name,git("cat-file","blob",":"+name.decode())) for name in names]
    assert data==files(out)==sources and len(data)==14 and dict(data)[b"src/lib.rt"]==edit
    print("MATCH",len(data),"files",sum(len(b) for _,b in data),"bytes")
    print("PASS complete paths and contents match Git")
    print("PASS symlink and overwrite refused, index, HEAD and working edit preserved")
    ys = [(b"out/"+p,b) for p,b in data]
    verify(sources,ys,0)
    p,b = ys[-1]
    for bad in (ys[:-1],ys+[ys[0]],ys[::-1],ys[:-1]+[(p,b+b"!")],ys[:-1]+[(p[4:],b)]):
        verify(sources,bad,2)
    verify(sources[::-1],ys[::-1],2)
    verify(sources+[sources[-1]],ys+[ys[-1]],2)
    print("PASS seven manifest changes refused")
    for count in (0,128,129):
        xs = [(str(100+i).encode(),b"") for i in range(count)]
        verify(xs,[(b"out/"+p,b) for p,b in xs],0 if count<=128 else 2)
    for n in (9999,10000,99999,100000):
        body = b"\0"*n
        verify([(b"a",body)],[(b"out/a",body)],0 if n<100000 else 2)
    print("PASS entry and body limits")
