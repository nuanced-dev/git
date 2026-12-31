"""Export a recovered decoder in a disposable copy of the public source package."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import shutil
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from largeexport.export import manifest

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
    r = subprocess.run([sys.executable,"-B",here.parent/"largeexport/export.py",*args],cwd=repo,
                       capture_output=True,env=isolated,timeout=60)
    assert (r.returncode,r.stdout)==(status,b""),r.stderr
    assert index.read_bytes()==before and git("rev-parse","HEAD")==head
    assert decoder.read_bytes()==working


def files(root):
    return sorted((os.fsencode(f.relative_to(root)),f.read_bytes())
                  for f in root.rglob("*") if f.is_file())


def verify(xs,ys,zs,want):
    r=subprocess.run([here/"candidate"],input=manifest(xs)+manifest(ys)+manifest(zs),capture_output=True)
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
    checkout()
    data = files(out)
    out.rename(repo/"candidate-export")
    assert git("checkout-index","--prefix=out/","--all")==b""
    sources = [(name,git("cat-file","blob",":"+name.decode())) for name in names]
    assert data==files(out)==sources and len(data)==14 and dict(data)[b"src/lib.rt"]==edit
    print("MATCH",len(data),"files",sum(len(b) for _,b in data),"bytes")
    print("PASS complete paths and contents match Git")
    assert git("write-tree").strip()==b"673001248c2248a56bb1b554656f7a1b5f3aa660"
    ys = [(b"out/"+p,b) for p,b in data]
    workspace = Path("/rt/rattle")
    with tempfile.TemporaryDirectory(prefix="gen_",dir=workspace) as folder:
        package = Path(folder)
        shutil.copytree(repo/"candidate-export",package,dirs_exist_ok=True)
        code = package/path
        code.write_bytes(edit[:-1]+b"!")
        verify(sources,ys,files(package),2)
        code.write_bytes(edit)
        verify(sources,ys,files(package)[:-1],2)
        verify(sources,ys[:-1],files(package),2)
        print("PASS changed source, missing build file and incomplete export refused")
        verify(sources,ys,files(package),0)
        print("PASS exact staged package before build")
        targets = ("reader","candidate")
        subprocess.run(["bash","/tmp/build.sh",*[f"//{package.name}:{t}" for t in targets]],
                       cwd=workspace,check=True)
        verify(sources,ys,files(package),0)
        print("PASS exact staged package after build")
        output = workspace/"bazel-bin"/package.name
        replay = repo/"replay"
        shutil.copytree(package,replay)
        verify(sources,ys,files(replay),0)
        for t in targets:
            shutil.copy2(output/t,replay/t)
            subprocess.run(["cmp",replay/t,output/(t+".verdict")],check=True)
            subprocess.run(["sha256sum",output/t,output/(t+".verdict")],check=True)
        print("PASS rebuilt reader and writer match their verdicts")
        ids = [git("rev-parse","HEAD~1^{tree}").strip()]
        ids.extend(line.split()[2] for line in git("ls-tree","-rd","HEAD~1").splitlines())
        assert len(ids)==4
        for oid in ids:
            body = git("cat-file","tree",oid)
            records = subprocess.check_output([replay/"reader"],input=body)
            expected = bytearray()
            for row in git("ls-tree","-z",oid).split(b"\0")[:-1]:
                meta,name = row.split(b"\t",1)
                mode,kind,ident = meta.split()
                expected.extend(bytes([kind==b"tree",len(name)])+name+bytes.fromhex(ident.decode()))
            assert records==expected
            assert subprocess.check_output([replay/"candidate"],input=records)==body
            print("TREE",oid.decode(),len(body),"bytes")
        print("PASS four package trees decoded and re-encoded exactly")
        for suite in ("test.py","codec.py"):
            subprocess.run([sys.executable,"-Bu",suite],cwd=replay,check=True)
        print("PASS both recovered suites")
