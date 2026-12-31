"""Rebuild the verifier after publishing two generations of the actual package against independent Git."""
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
files = ["src/lib.rt","specs/Lib.antt","proofs/Lib.antt","proofs/Invariants.antt",
         "main.rs","BUILD.bazel","check.sh","test.py"]
sources = {"headbuild/"+f:(here/f).read_bytes() for f in files}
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


def packet(rows):
    return bytes([len(rows)])+b"".join(len(p).to_bytes(2,"big")+len(b).to_bytes(2,"big")+p+b
                                       for p,b in rows)


def challenge(binary,original,recovered,listing):
    def run(left,right,status,raw=None):
        if raw is None:
            raw = b"".join(p+b"\0" for p,_ in left)
        p = subprocess.run([binary],input=packet(left)+packet(right)+raw,capture_output=True,env=isolated)
        assert p.returncode == status and not p.stdout, (p.returncode,p.stderr[:100])
    run(original,recovered,0,listing)
    for bad in (listing[:-1],listing+b"extra\0",b"obsolete\0"+listing,listing.replace(b"\0",b"\n"),b""):
        run(original,recovered,2,bad)
    path,body = recovered[0]
    run(original,original,2)
    run(original,[(b"bad/"+path[4:],body)]+recovered[1:],2)
    for bad in (recovered[:-1],recovered[::-1],recovered+recovered[:1],
                [(path+b"x",body)]+recovered[1:],[(path,body+b"x")]+recovered[1:]):
        run(original,bad,2)
    for bad in ([],original[::-1],original[:1]*2,[(b"../x",b"")],[(b".git/x",b"")],
                [(b"x",b"x"*10000)],[(b"%03d"%i,b"") for i in range(129)]):
        run(bad,[(b"out/"+p,b) for p,b in bad],2)
    run([(b"x",bytes(9999))],[(b"out/x",bytes(9999))],0)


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
    first = dict(list(sources.items())[:4])
    first["headbuild/src/lib.rt"] += b"\n// first revision\n"
    first["obsolete"] = b"temporary\n"
    stage(first)
    check(b"","root",first)
    parent = candidate("headref/head.py",".git").strip()
    stage({"obsolete":None,"headbuild/src/lib.rt":sources["headbuild/src/lib.rt"],
           **dict(list(sources.items())[4:])})
    for root in (repo,oracle):
        (root/"headbuild/src/lib.rt").write_bytes(b"unstaged\n")
    check(parent,"child",sources)
    git(repo,"fsck","--strict","--no-dangling")
    print("PASS candidate init, two matching Git histories and strict fsck")
    original = sorted((name.encode(),body) for name,body in sources.items())
    tip = candidate("headref/head.py",".git").strip()
    tree = candidate("commitlink/resolve.py",".git/objects",tip,"^{tree}").strip()
    listing = candidate("treefiles/cli.py","--git-dir",".git","ls-tree","-rz","--name-only",tree)
    assert listing == git(oracle,"ls-tree","-rz","--name-only","HEAD")
    assert listing == b"".join(p+b"\0" for p,_ in original)
    print("PASS complete recursive listing matches Git after mixed edit, deletion and additions")
    for root in (repo,oracle):
        (root/"headbuild/extra.rt").write_bytes(b"untracked")
        (root/".git/index").unlink()
    assert candidate("readhead/import_head.py","read-tree","HEAD") == git(oracle,"read-tree","HEAD") == b""
    flags = ["checkout-index","--prefix=out/","--all"]
    old = (repo/".git/index").read_bytes()
    assert candidate("checkoutall/export.py",*flags) == git(oracle,*flags) == b""
    assert (repo/".git/index").read_bytes() == old
    assert git(repo,"ls-files","--stage","-z") == git(oracle,"ls-files","--stage","-z")
    print("PASS independent Git index and checkout agree after rebuilding both indexes from HEAD")
    original = sorted((name.encode(),body) for name,body in sources.items())
    recovered = manifest(repo)
    assert recovered == manifest(oracle) == [(b"out/"+p,b) for p,b in original]
    challenge(here/"candidate",original,recovered,listing)
    print("PASS 8 committed files recovered, broken edit and untracked file excluded")
    workspace = Path("/rt/rattle")
    with tempfile.TemporaryDirectory(prefix="staged_",dir=workspace) as fresh:
        package = Path(fresh)
        shutil.copytree(repo/"out/headbuild",package,dirs_exist_ok=True)
        for name,body in sources.items():
            assert (package/name.removeprefix("headbuild/")).read_bytes() == body
        subprocess.run(["bash","/tmp/build.sh",f"//{package.name}:candidate"],cwd=workspace,check=True)
        out = workspace/"bazel-bin"/package.name
        binary = out/"candidate"
        subprocess.run(["sha256sum",binary,out/"candidate.verdict",out/"headbuild.theorem"],check=True)
        assert binary.read_bytes() == (out/"candidate.verdict").read_bytes()
        print("PASS recovered build matches its own verdict")
        challenge(binary,original,recovered,listing)
        print("PASS both builds accept 2 valid manifests and refuse 19 challenges each")
        print("Identical executable bytes:",binary.read_bytes() == (here/"candidate").read_bytes())
        def code(exe,label):
            target = Path(tmp)/label
            subprocess.run(["objcopy","-O","binary","--only-section=.text",exe,target],check=True)
            return target.read_bytes()
        text = code(binary,"rebuilt")
        assert text and text == code(here/"candidate","original")
        print("PASS rebuilt executable has identical .text bytes")
