import os
from pathlib import Path
import subprocess
import sys
import tempfile
import shutil

here = Path(__file__).resolve().parent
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


def git(*args,data=b""):
    return subprocess.run(["/git/git",*args],cwd=repo,input=data,
                          capture_output=True,check=True).stdout


def commit(root,*parents):
    args = [x for parent in parents for x in ("-p",parent)]
    return git("commit-tree",root,*args,data=b"snapshot\n").strip()





def run(tool,*args,status=0,data=b""):
    r = subprocess.run([sys.executable,"-B",here.parent/tool/"cli.py",*args],
                       cwd=repo,input=data,env=isolated,capture_output=True,timeout=240)
    assert r.returncode==status,r.stderr
    if status:
        assert not r.stdout
    return r.stdout


def manifest(files):
    return bytes([len(files)])+b"".join(
        len(p).to_bytes(2,"big")+len(b).to_bytes(4,"big")+p+b for p,b in files)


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
    old = "a63b22ed16404665f01c5fb49c7b5c1249312f4c"
    new = "d7e2f97d5415c4f43fcaa9e022a4cbfb16b4e983"
    empty = git("mktree").strip().decode()
    tip = commit(new,commit(old,commit(empty)))
    git("update-ref","refs/heads/main",tip)
    index = repo/".git/index"
    run("bigindex","read-tree","HEAD")
    initial = index.read_bytes()
    prefix = "blob/trees"
    paths = git("ls-files","-z","--",prefix).split(b"\0")[:-1]
    assert len(paths)==14
    git("checkout-index","--",*paths)
    assert index.read_bytes()==initial
    print("SOURCE",len(paths),"decoder package files in",len(git("ls-files","-z").split(b"\0"))-1,"entries")
    decoder = prefix+"/src/lib.rt"
    code = repo/decoder
    original = code.read_bytes()
    edit = original+b"\n// local edit\n"
    code.write_bytes(edit)
    run("bigadd","--literal-pathspecs","add","--",decoder)
    saved = index.read_bytes()
    working = edit+b"// unstaged\n"
    code.write_bytes(working)
    assert git("cat-file","blob","HEAD:"+decoder)==original
    assert git("cat-file","blob",":"+decoder)==edit
    print("HEAD",len(original),"bytes   index",len(edit),"bytes   working file",len(working),"bytes")
    names = run("dirfiles","--literal-pathspecs","ls-files","-z","--",prefix)
    assert names==b"".join(p+b"\0" for p in paths)
    cmd = ["checkout-index","--prefix=out/","-z","--stdin"]
    assert run("dircheckout",*cmd,data=names)==b""
    out = repo/"out"
    data = files(out)
    out.rename(repo/"candidate-export")
    assert git(*cmd,data=names)==b""
    sources = [(p,git("cat-file","blob",":"+p.decode())) for p in paths]
    assert data==files(out)==sources and dict(data)[decoder.encode()]==edit
    assert index.read_bytes()==saved and code.read_bytes()==working
    print("MATCH",len(data),"files",sum(len(b) for _,b in data),"bytes")
    print("PASS complete paths and contents match Git")
    root = git("write-tree","--prefix=blob/trees/").strip()
    assert root==b"673001248c2248a56bb1b554656f7a1b5f3aa660"
    path = "src/lib.rt"
    ys = [(b"out/"+p,b) for p,b in data]
    workspace = Path("/rt/rattle")
    with tempfile.TemporaryDirectory(prefix="gen_",dir=workspace) as folder:
        package = Path(folder)
        shutil.copytree(repo/"candidate-export"/prefix,package,dirs_exist_ok=True)
        wrong = [(p.replace(b"blob/trees/",b"blob/treef/"),b) for p,b in sources]
        verify(wrong,[(b"out/"+p,b) for p,b in wrong],files(package),2)
        print("PASS crossed package prefix refused")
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
        ids = [root]
        ids.extend(line.split()[2] for line in git("ls-tree","-rd",root).splitlines())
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
