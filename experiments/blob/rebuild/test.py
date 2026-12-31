"""Rebuild the verifier after publishing two generations of the actual package against independent Git."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

for k in list(os.environ):
    if k.startswith("GIT_"):
        del os.environ[k]
os.environ.update(GIT_EXEC_PATH="/git",GIT_CONFIG_GLOBAL="/dev/null",
                  GIT_CONFIG_NOSYSTEM="1",GIT_INDEX_VERSION="2")
for role in ("AUTHOR","COMMITTER"):
    for key,value in (("NAME","Test"),("EMAIL","test@example.org"),("DATE","1117148400 +0000")):
        os.environ[f"GIT_{role}_{key}"] = value
here = Path.cwd()
files = ["src/lib.rt","specs/Lib.antt","proofs/Lib.antt","proofs/Invariants.antt",
         "main.rs","BUILD.bazel","check.sh","test.py"]
sources = {"rebuild/"+f:(here/f).read_bytes() for f in files}
isolated = {**os.environ,"PATH":"/nonexistent"}
isolated.pop("GIT_EXEC_PATH")


def git(root,*args):
    return subprocess.run(["/git/git",*args],cwd=root,capture_output=True,check=True).stdout


def candidate(script,*args):
    return subprocess.run([sys.executable,here.parent/script,*args],cwd=repo,
                          capture_output=True,check=True,env=isolated,timeout=120).stdout


def stage(items):
    for name,body in items.items():
        for root in (repo,oracle):
            file = root/name
            file.parent.mkdir(exist_ok=True,parents=True)
            file.write_bytes(body)
            file.chmod(0o644)
        candidate("addfile/add.py","add","--",name)
        git(oracle,"--literal-pathspecs","add","--",name)


def graph(root,oid):
    result = {}
    for row in git(root,"rev-list","--objects",oid).splitlines():
        obj = row.split()[0]
        kind = git(root,"cat-file","-t",obj).strip()
        result[obj] = (kind,git(root,"cat-file",kind,obj))
    return result


def check(parent,label,expected):
    output = candidate("advance/publish.py","main",parent,label)
    tree = git(oracle,"write-tree").strip()
    args = ["-p",parent] if parent else []
    assert output == git(oracle,"commit-tree",tree,*args,"-m",label)
    oid = output.strip()
    git(oracle,"update-ref","refs/heads/main",oid,parent or b"0"*40)
    for root in (repo,oracle):
        assert git(root,"rev-parse","HEAD") == output
        assert (root/".git/HEAD").read_bytes() == b"ref: refs/heads/main\n"
    assert git(repo,"ls-files","--stage","-z") == git(oracle,"ls-files","--stage","-z")
    objects = graph(repo,b"HEAD")
    assert objects == graph(oracle,b"HEAD")
    print(f"{label:6}  {len(expected)} files  {len(objects):2} objects  HEAD {oid[:12].decode()}")


def packet(rows):
    return bytes([len(rows)])+b"".join(len(p).to_bytes(2,"big")+len(b).to_bytes(2,"big")+p+b
                                       for p,b in rows)


def challenge(binary,original,recovered):
    def run(left,right,status):
        p = subprocess.run([binary],input=packet(left)+packet(right),capture_output=True,env=isolated)
        assert p.returncode == status and not p.stdout, (p.returncode,p.stderr[:100])
    run(original,recovered,0)
    path,body = recovered[0]
    for bad in (recovered[:-1],recovered[::-1],recovered+recovered[:1],
                [(path+b"x",body)]+recovered[1:],[(path,body+b"x")]+recovered[1:]):
        run(original,bad,2)
    for bad in ([],recovered[::-1],recovered[:1]*2,[(b"../x",b"")],[(path,b"x"*10000)],
                [(b"%03d"%i,b"") for i in range(129)]):
        run(bad,bad,2)
    run([(b"x",bytes(9999))],[(b"x",bytes(9999))],0)


with tempfile.TemporaryDirectory() as tmp:
    repo,oracle = Path(tmp)/"candidate",Path(tmp)/"oracle"
    subprocess.run([sys.executable,here.parent/"initrepo/init.py","init","-b","main",repo.name],
                   cwd=tmp,check=True,env=isolated)
    git(tmp,"init","-q","--template=","-b","main","--object-format=sha1",oracle.name)
    git(oracle,"config","core.logAllRefUpdates","false")
    first = dict(list(sources.items())[:4])
    stage(first)
    check(b"","root",first)
    parent = candidate("headref/head.py",".git").strip()
    stage(dict(list(sources.items())[4:]))
    for root in (repo,oracle):
        (root/"rebuild/src/lib.rt").write_bytes(b"unstaged\n")
    check(parent,"child",sources)
    git(repo,"fsck","--strict","--no-dangling")
    print("PASS candidate init, two matching Git histories and strict fsck")
    original = sorted((name.encode(),body) for name,body in sources.items())
    recovered = [(name,candidate("headfile/cli.py","--git-dir",".git","show",b"HEAD:"+name,"--"))
                 for name,_ in original]
    assert original == recovered
    challenge(here/"candidate",original,recovered)
    print("PASS 8 recovered sources match, including the staged kernel")

    workspace = Path("/rt/rattle")
    with tempfile.TemporaryDirectory(prefix="recovered_",dir=workspace) as fresh:
        package = Path(fresh)
        for name,body in recovered:
            file = package/name.decode().removeprefix("rebuild/")
            file.parent.mkdir(parents=True,exist_ok=True)
            file.write_bytes(body)
            assert file.read_bytes() == sources[name.decode()]
        subprocess.run(["bash","/tmp/build.sh",f"//{package.name}:candidate"],cwd=workspace,check=True)
        out = workspace/"bazel-bin"/package.name
        binary = out/"candidate"
        subprocess.run(["sha256sum",binary,out/"candidate.verdict",out/"rebuild.theorem"],check=True)
        assert binary.read_bytes() == (out/"candidate.verdict").read_bytes()
        print("PASS recovered build matches its own verdict")
        challenge(binary,original,recovered)
        print("PASS both builds accept 2 valid manifests and refuse 11 challenges each")
        print("Identical executable bytes:",binary.read_bytes() == (here/"candidate").read_bytes())
