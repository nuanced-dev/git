"""Recover and rebuild the index installer, then run it against Git."""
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
files = ["src/lib.rt","specs/Lib.antt","proofs/Lib.antt","files.py",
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
    from installbuild.files import capture, verify, observe
    stage(sources)
    check(b"","root",sources)
    git(repo,"fsck","--strict","--no-dangling")
    pin = git(oracle,"rev-parse","HEAD").strip()
    print("PASS all reachable objects agree with Git and strict fsck passes")
    for root in (repo,oracle):
        (root/"src/lib.rt").write_bytes(b"broken")
        (root/".git/index").unlink()
    assert candidate("branchinstall/files.py",".git","main",pin)==git(oracle,"read-tree","HEAD")==b""
    assert git(repo,"ls-files","--stage","-z")==git(oracle,"ls-files","--stage","-z")
    flags = ["checkout-index","--prefix=out/","--all"]
    assert candidate("checkoutall/export.py",*flags)==git(oracle,*flags)==b""
    baseline = sorted((p.encode(),b) for p,b in sources.items())
    assert manifest(repo)==manifest(oracle)==[(b"out/"+p,b) for p,b in baseline]
    assert (repo/"src/lib.rt").read_bytes()==b"broken"
    print("PASS recovered all eight index installer files from the committed tree")
    workspace = Path("/rt/rattle")
    with tempfile.TemporaryDirectory(prefix="install_",dir=workspace) as fresh:
        package = Path(fresh)
        shutil.copytree(repo/"out",package,dirs_exist_ok=True)
        args = (repo/".git",b"main",pin,0,pin,baseline,package)
        before = capture(*args)
        subprocess.run(["bash","/tmp/build.sh",f"//{package.name}:candidate"],cwd=workspace,check=True)
        out = workspace/"bazel-bin"/package.name
        binary = out/"candidate"
        subprocess.run(["sha256sum",binary,out/"candidate.verdict",out/"branchinstall.theorem"],check=True)
        assert binary.read_bytes()==(out/"candidate.verdict").read_bytes()
        assert before==capture(*args)
        print("PASS rebuilt index installer matches its verdict and both package observations agree")

        replay = here.parent/"recovered"
        shutil.copytree(package,replay)
        shutil.copy2(binary,replay/"candidate")
        assert (replay/"candidate").read_bytes()==(out/"candidate.verdict").read_bytes()
        index = repo/".git/index"
        first = index.read_bytes()
        index.unlink()
        assert candidate("recovered/files.py",".git","main",pin)==b""
        second = index.read_bytes()
        later = observe(repo/".git",b"main")
        verify(before,later,second)
        assert first==second and before==capture(*args)
        assert git(repo,"ls-files","--stage","-z")==git(oracle,"ls-files","--stage","-z")
        print(f"PASS rebuilt installer recreated all {len(second)} index bytes for its own sources")

        def reject(data):
            try:
                verify(before,later,data)
            except subprocess.CalledProcessError as exc:
                assert exc.returncode==2
            else:
                raise AssertionError("accepted changed index")

        reject(second[:-1])
        reject(second+b"x")
        reject(second[:-1]+bytes([second[-1]^1]))
        # Construct a second valid, extension-free Git index with one changed blob.
        env = dict(os.environ,GIT_INDEX_FILE=str(Path(tmp)/"different"))
        git(oracle,"add","src/lib.rt")
        listing = git(oracle,"ls-files","--stage","-z")
        assert listing!=git(repo,"ls-files","--stage","-z")
        subprocess.run(["/git/git","update-index","-z","--index-info"],
                       input=listing,cwd=oracle,env=env,check=True)
        assert subprocess.check_output(["/git/git","ls-files","--stage","-z"],
                                       cwd=oracle,env=env)==listing
        other = Path(env["GIT_INDEX_FILE"]).read_bytes()
        assert len(other)==len(second)
        reject(other)
        print("PASS truncated, extended, damaged and valid substituted indexes refused")
        (repo/"out").rename(repo/"first-export")
        assert candidate("checkoutall/export.py",*flags)==b""
        assert manifest(repo)==manifest(oracle)
        assert before==capture(*args)
        print("PASS second export matches Git and the original eight package files")
        subprocess.run([sys.executable,"-u","test.py"],cwd=replay,check=True)
        print("PASS recovered installer suite ran against the rebuilt executable")
