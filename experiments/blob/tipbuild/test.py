"""Recover and rebuild the branch checker, then run it against Git."""
from pathlib import Path
import os
import shutil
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
files = ["src/lib.rt","specs/Lib.antt","proofs/Lib.antt","tip.py",
         "main.rs","BUILD.bazel","check.sh","test.py"]
sources = {f:(here/f).read_bytes() for f in files}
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
            if body is None:
                file.unlink()
                continue
            file.parent.mkdir(exist_ok=True,parents=True)
            file.write_bytes(body)
            file.chmod(0o644)
    candidate("blobguard/batch.py","add","--",*items)
    git(oracle,"--literal-pathspecs","add","--",*items)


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


def manifest(root):
    result = []
    for file in sorted((root/"out").rglob("*")):
        assert not file.is_symlink()
        if not file.is_dir():
            assert file.is_file()
            result.append((os.fsencode(file.relative_to(root)),file.read_bytes()))
    return sorted(result)


with tempfile.TemporaryDirectory() as tmp:
    repo,oracle = Path(tmp)/"candidate",Path(tmp)/"oracle"
    subprocess.run([sys.executable,here.parent/"initrepo/init.py","init","-b","main",repo.name],
                   cwd=tmp,check=True,env=isolated)
    git(tmp,"init","-q","--template=","-b","main","--object-format=sha1",oracle.name)
    git(oracle,"config","core.logAllRefUpdates","false")
    from tipbuild.files import capture, verify, observe
    stage(sources)
    check(b"","root",sources)
    git(repo,"fsck","--strict","--no-dangling")
    pin = git(oracle,"rev-parse","HEAD").strip()
    print("PASS all reachable objects agree with Git and strict fsck passes")
    for root in (repo,oracle):
        (root/"src/lib.rt").write_bytes(b"broken")
        (root/".git/index").unlink()
    assert candidate("ancestorinstall/files.py",".git",pin,"0")==git(oracle,"read-tree","HEAD")==b""
    assert git(repo,"ls-files","--stage","-z")==git(oracle,"ls-files","--stage","-z")
    flags = ["checkout-index","--prefix=out/","--all"]
    assert candidate("checkoutall/export.py",*flags)==git(oracle,*flags)==b""
    baseline = sorted((p.encode(),b) for p,b in sources.items())
    assert manifest(repo)==manifest(oracle)==[(b"out/"+p,b) for p,b in baseline]
    assert (repo/"src/lib.rt").read_bytes()==b"broken"
    print("PASS recovered all eight branch checker files from the committed tree")
    workspace = Path("/rt/rattle")
    with tempfile.TemporaryDirectory(prefix="tip_",dir=workspace) as fresh:
        package = Path(fresh)
        shutil.copytree(repo/"out",package,dirs_exist_ok=True)
        args = (repo/".git",b"main",pin,0,pin,baseline,package)
        before = capture(*args)
        subprocess.run(["bash","/tmp/build.sh",f"//{package.name}:candidate"],cwd=workspace,check=True)
        out = workspace/"bazel-bin"/package.name
        binary = out/"candidate"
        subprocess.run(["sha256sum",binary,out/"candidate.verdict",out/"branchtip.theorem"],check=True)
        assert binary.read_bytes()==(out/"candidate.verdict").read_bytes()
        assert before==capture(*args)
        print("PASS rebuilt branch checker matches its verdict and both package observations agree")

        def challenge(status):
            head,line = observe(repo/".git",b"main")
            try:
                verify(before,(head,line))
            except subprocess.CalledProcessError as exc:
                assert exc.returncode==status==2
            else:
                assert status==0
            request = bytes([len(head)])+head+line+pin+b"main"
            for exe in (here/"candidate",binary):
                r = subprocess.run([exe],input=request,capture_output=True,env=isolated,timeout=30)
                assert r.returncode==status and not r.stdout

        challenge(0)
        git(repo,"update-ref","refs/heads/other",pin)
        git(repo,"symbolic-ref","HEAD","refs/heads/other")
        assert git(repo,"rev-parse","HEAD").strip()==pin
        challenge(2)
        git(repo,"symbolic-ref","HEAD","refs/heads/main")
        alternate = git(repo,"commit-tree","HEAD^{tree}","-p",pin,"-m","next").strip()
        git(repo,"update-ref","refs/heads/main",alternate,pin)
        challenge(2)
        git(repo,"update-ref","refs/heads/main",pin,alternate)
        git(repo,"update-ref","--no-deref","HEAD",pin)
        challenge(2)
        git(repo,"symbolic-ref","HEAD","refs/heads/main")
        challenge(0)
        print("PASS wrong branch at same tip, advanced main and detached HEAD refused")
        print("PASS restored main accepted after intermediate changes")
        replay = Path(tmp)/"replay"
        shutil.copytree(package,replay)
        shutil.copy2(binary,replay/"candidate")
        assert (replay/"candidate").read_bytes()==(out/"candidate.verdict").read_bytes()
        subprocess.run([sys.executable,"-u","test.py"],cwd=replay,check=True)
        print("PASS recovered test suite ran against the rebuilt executable")
