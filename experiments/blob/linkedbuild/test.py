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




def run(root,path,status=0):
    r = subprocess.run([sys.executable,"-B",here.parent/"linkedcheckout/cli.py","checkout-index","--prefix=out/","-z","--stdin"],input=path,
                       cwd=root,env=isolated,capture_output=True,timeout=240)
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


def verify(xs,ys,zs,want,records=None):
    r=subprocess.run([here/"candidate"],input=manifest(xs)+manifest(ys)+manifest(zs)+manifest(rows if records is None else records),capture_output=True)
    assert (r.returncode,r.stdout)==(want,b"")


with tempfile.TemporaryDirectory() as tmp:
    repo = Path(tmp)/"repo"
    repo.mkdir()
    git("init","-q","--template=","--object-format=sha1","-b","main")
    subprocess.run(["/git/git","unpack-objects","-q"],cwd=repo,
                   stdin=sys.stdin.buffer,check=True)
    old = "a63b22ed16404665f01c5fb49c7b5c1249312f4c"
    new = "d7e2f97d5415c4f43fcaa9e022a4cbfb16b4e983"
    empty = git("mktree").strip().decode()
    tip = commit(new,commit(old,commit(empty)))
    git("update-ref","refs/heads/main",tip)
    primary = (repo/".git/HEAD").read_bytes()
    attached = Path(tmp)/"review"
    detached = Path(tmp)/"prior"
    git("worktree","add","--no-checkout","-b","verified-git",attached,"HEAD")
    git("worktree","add","--no-checkout","--detach",detached,"HEAD~1")
    git("read-tree","HEAD")
    primary_index = (repo/".git/index").read_bytes()
    print("SOURCE attached tip and detached parent in two linked worktrees")

    def index(root):
        return repo/".git/worktrees"/root.name/"index"

    for root in (attached,detached):
        git("-C",root,"read-tree","HEAD")
    path = "blob/trees/src/lib.rt"
    source = git("show","HEAD:"+path)
    target = attached/path
    target.parent.mkdir(parents=True)
    edited = source+b"\n// staged in review\n"
    target.write_bytes(edited)
    git("-C",attached,"add","--",path)
    working = edited+b"// working only\n"
    target.write_bytes(working)
    print("SOURCE decoder bytes",len(source),"staged",len(edited),"working",len(working))
    indexes = [index(attached),index(detached),repo/".git/index"]
    before = [i.read_bytes() for i in indexes]

    names = git("-C",attached,"ls-files","-z","--","blob/trees")
    assert names.count(b"\0")==14 and names==git("-C",detached,"ls-files","-z","--","blob/trees")
    prefix = "blob/trees"
    assert run(attached,names)==b""
    out = attached/"out"
    data = files(out)
    git("-C",attached,"checkout-index","--prefix=oracle/","-z","--stdin",data=names)
    staged = git("-C",attached,"ls-files","-sz","--",prefix).split(b"\0")[:-1]
    rows = [(r[7:47],r+b"\0") for r in staged]
    sources = [(r[50:],git("cat-file","blob",r[7:47])) for r in staged]
    assert data==files(attached/"oracle")==sources and dict(data)[path.encode()]==edited
    print("MATCH",len(data),"files",sum(len(b) for _,b in data),"bytes")
    print("PASS complete linked export matches staged Git blobs")
    copy = Path(tmp)/"oracle-index"
    copy.write_bytes(before[0])
    root = subprocess.check_output(["/git/git","write-tree","--prefix=blob/trees/"],
        cwd=attached,env=dict(os.environ,GIT_INDEX_FILE=str(copy))).strip()
    edit = edited
    path = "src/lib.rt"
    ys = [(b"out/"+p,b) for p,b in data]
    workspace = Path("/rt/rattle")
    with tempfile.TemporaryDirectory(prefix="gen_",dir=workspace) as folder:
        package = Path(folder)
        shutil.copytree(out/prefix,package,dirs_exist_ok=True)
        verify(sources,ys,files(package),2,rows[::-1])
        verify(sources,ys,files(package),2,rows[:-1])
        print("PASS reordered and incomplete index rows refused")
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
    assert before==[i.read_bytes() for i in indexes] and target.read_bytes()==working
    assert (repo/".git/HEAD").read_bytes()==primary
    print("PASS three indexes and divergent working edit unchanged")
