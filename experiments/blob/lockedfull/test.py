import shutil
import os
from pathlib import Path
import subprocess
import sys
import tempfile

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


with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)/"candidate"
    base.mkdir()
    repo = base/"repo"
    repo.mkdir()
    git("init","-q","--template=","--object-format=sha1","-b","main")
    git("config","core.logAllRefUpdates","false")
    subprocess.run(["/git/git","unpack-objects","-q"],cwd=repo,
                   stdin=sys.stdin.buffer,check=True)
    old = "a63b22ed16404665f01c5fb49c7b5c1249312f4c"
    new = "d7e2f97d5415c4f43fcaa9e022a4cbfb16b4e983"
    empty = git("mktree").strip().decode()
    tip = commit(new,commit(old,commit(empty)))
    git("update-ref","refs/heads/main",tip)
    primary = (repo/".git/HEAD").read_bytes()
    import cli
    git("read-tree","HEAD")
    initial = (repo/".git/index").read_bytes()
    other = Path(tmp)/"reference"
    shutil.copytree(repo,other/"repo")
    basegit = repo/".git"
    heads = basegit/"refs/heads"
    target = heads/"verified-git"
    lock = heads/"verified-git.lock"
    name = b"verified-git"
    line = tip+b"\n"

    flags = ["worktree","add","--lock","--reason","hold for review","-b"]
    def run(branch=name,code=128,work="review"):
        r = subprocess.run([sys.executable,"-B",here/"cli.py",*flags,branch,work,"HEAD"],
                           cwd=repo,env=isolated,capture_output=True,timeout=1800)
        assert (r.returncode,r.stdout)==(code,b""),r.stderr

    for bad in ("main","../escape","-bad","a/b","a"*64,""):
        run(bad)
    for marker in (lock,basegit/"packed-refs",heads/"main.lock",basegit/"HEAD.lock"):
        marker.write_bytes(b"held")
        run()
        assert marker.read_bytes()==b"held" and not target.exists()
        marker.unlink()
    target.symlink_to(heads/"main")
    run()
    assert target.is_symlink()
    target.unlink()
    head = basegit/"HEAD"
    head.unlink()
    run()
    for data in (line,b"ref: refs/heads/missing\n",b"ref: refs/heads/main"):
        head.write_bytes(data)
        run()
    head.write_bytes(primary)
    (heads/"main").write_bytes(new.encode()+b"\n")
    run()
    (heads/"main").write_bytes(line)
    assert not target.exists() and not lock.exists()
    print("PASS missing or detached HEAD, tree, packed refs and unsafe names refused")
    print("PASS held locks and symbolic destination preserved")

    root = base/"review"
    registry = basegit/"worktrees"
    admin = registry/"review"
    assert not registry.exists() and not root.exists()
    run(work="../escape")
    root.mkdir()
    (root/"keep").write_bytes(b"keep")
    run()
    assert not target.exists() and (root/"keep").read_bytes()==b"keep"
    (root/"keep").unlink()
    root.rmdir()
    root.symlink_to(repo)
    run()
    assert root.is_symlink() and not target.exists()
    root.unlink()
    admin.mkdir(parents=True)
    run()
    assert not target.exists() and not root.exists()
    admin.rmdir()
    print("PASS occupied worktree, symlink and reserved admin left branch absent")

    sibling = b"ref: refs/heads/verified-git\n"
    obj = cli.kernel(b"\0"+tip)
    raw = cli.load(basegit/"objects",obj)
    a,m = map(os.fsencode,(admin,root/".git"))
    body = b"hold for review\n"
    fields = [primary,b"main",line,name,line,b"gitdir: "+a+b"\n",m+b"\n",a,m,b"../..\n",
              sibling,a+b"/locked",body[:-1],body,body,obj,tip]
    assert subprocess.check_output([here/"candidate"],input=cli.packet(fields,raw))==new.encode()+b"\n"
    for i,value in [(10,primary),(14,b"changed"),(11,a+b"/index"),(4,git("rev-parse","HEAD~1")),(16,b"0"*40),(3,b"other")]:
        bad = fields.copy()
        bad[i] = value
        r = subprocess.run([here/"candidate"],input=cli.packet(bad,raw),capture_output=True)
        assert (r.returncode,r.stdout)==(2,b"")
    print("PASS wrong lock, crossed HEAD, wrong revision, digest and destination refused")
    print("SOURCE verified checkout root",new)
    run(code=0)
    print("PASS candidate created branch, linked index and working files with Git off PATH")
    expected = other/"review"
    git("-C",other/"repo",*flags,name,expected,"HEAD")
    assert target.read_bytes()==line and (admin/"HEAD").read_bytes()==sibling
    assert git("show-ref")==git("-C",other/"repo","show-ref")
    def inventory(parent):
        return git("-C",parent/"repo","worktree","list","--porcelain","-z").replace(os.fsencode(parent)+b"/",b"ROOT/")
    assert inventory(base)==inventory(other)
    assert git("-C",root,"rev-parse","HEAD^{tree}")==git("-C",expected,"rev-parse","HEAD^{tree}")==new.encode()+b"\n"
    print("MATCH branch, root tree and worktree listing")
    index = (admin/"index").read_bytes()
    rows = git("-C",root,"ls-files","-sz")
    assert rows==git("-C",expected,"ls-files","-sz") and rows.count(b"\0")==2349
    print("MATCH 2349 staged entries")
    def snapshot(directory):
        return {str(f.relative_to(directory)):(f.stat().st_mode & 0o777,f.read_bytes())
                for f in directory.rglob("*") if f.is_file() and f!=directory/".git"}
    files = snapshot(root)
    assert files==snapshot(expected) and len(files)==2349
    total = sum(len(body) for mode,body in files.values())
    assert total==36863141
    print("MATCH",len(files),"files",total,"bytes and permission bits")
    alternate = Path(tmp)/"oracle-index"
    alternate.write_bytes(index)
    subprocess.run(["/git/git","diff","--quiet","--"],cwd=root,check=True,
                   env=dict(os.environ,GIT_INDEX_FILE=str(alternate)))
    print("PASS Git diff --quiet on the full checkout")
    assert (admin/"locked").read_bytes()==(other/"repo/.git/worktrees/review/locked").read_bytes()==body
    print("MATCH lock survived checkout, 16 marker bytes")
    def compare(label):
        actual = subprocess.check_output(
            [sys.executable,"-B",here.parent/"worktreelock/cli.py","worktree","list","--porcelain","-z"],
            cwd=repo,env=isolated)
        assert actual==git("worktree","list","--porcelain","-z")
        assert inventory(base)==inventory(other)
        print("MATCH",label,actual.count(b"\0\0"),"records")

    compare("locked")
    subprocess.run([sys.executable,"-B",here.parent/"worktreeunlock/cli.py","worktree","unlock","review"],
                   cwd=repo,env=isolated,check=True)
    git("-C",other/"repo","worktree","unlock",expected)
    assert not (admin/"locked").exists()
    compare("unlocked")
    run(work="unused")
    run(branch="unused")
    assert not (base/"unused").exists() and not (heads/"unused").exists()
    assert (admin/"index").read_bytes()==index and files==snapshot(root)
    assert head.read_bytes()==primary and (basegit/"index").read_bytes()==initial
    assert (heads/"main").read_bytes()==line and not (basegit/"logs").exists()
    print("PASS repeats refused and primary HEAD, main and both indexes preserved")
