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

    flags = ["worktree","add","--no-checkout","--lock","--reason","hold for review","-b"]
    def run(branch=name,code=128,work="review",options=flags):
        r = subprocess.run([sys.executable,"-B",here/"cli.py",*options,branch,work,"HEAD"],
                           cwd=repo,env=isolated,capture_output=True)
        assert (r.returncode,r.stdout)==(code,b""),r.stderr

    for reason in (""," padded","trailing ","line\nbreak","x"*256):
        run(options=flags[:5]+[reason,"-b"])
        assert not target.exists() and not (base/"review").exists()
    print("PASS invalid reasons refused before creating a branch")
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

    a,m = map(os.fsencode,(admin,root/".git"))
    sibling = b"ref: refs/heads/verified-git\n"
    fields = [primary,b"main",line,name,line,b"gitdir: "+a+b"\n",m+b"\n",a,m,b"../..\n",sibling,
              a+b"/locked",b"hold for review",b"hold for review\n",b"hold for review\n"]
    for i,value in [(4,git("rev-parse","HEAD~1")),(3,b"main"),(1,b"other"),
                    (5,b"gitdir: /wrong\n"),(9,b"..\n"),(10,primary),(11,a+b"/HEAD"),(12,b"other"),(14,b"changed\n")]:
        bad = fields.copy()
        bad[i] = value
        r = subprocess.run([here/"candidate"],input=cli.packet(bad[:-1],bad[-1]),capture_output=True)
        assert (r.returncode,r.stdout)==(2,b"")
    print("PASS wrong revision, names, links sibling HEAD and lock bytes refused")
    run(code=0)
    assert git("-C",other/"repo",*flags,name,other/"review","HEAD")==b""
    assert target.read_bytes()==line==(other/"repo/.git/refs/heads/verified-git").read_bytes()
    assert git("show-ref")==git("-C",other/"repo","show-ref")
    print("MATCH verified-git",tip.decode(),"41 bytes")
    run(work="unused")
    run(branch="unused")
    assert not (base/"unused").exists() and not (heads/"unused").exists()
    assert not lock.exists() and target.read_bytes()==line
    print("PASS existing branch and worktree refused independently")
    def metadata(parent):
        d = parent/"repo/.git/worktrees/review"
        w = parent/"review"
        assert {x.name for x in w.iterdir()}=={".git"}
        assert (d/"refs").is_dir() and not list((d/"refs").iterdir())
        return {p.name:p.read_bytes().replace(os.fsencode(parent)+b"/",b"ROOT/")
                for p in [w/".git",*d.iterdir()] if p.name!="refs"}
    assert metadata(base)==metadata(other) and len(metadata(base))==5
    print("MATCH five metadata files and empty working directory except .git")
    def inventory(root):
        return git("-C",root/"repo","worktree","list","--porcelain","-z").replace(os.fsencode(root)+b"/",b"ROOT/")
    assert inventory(base)==inventory(other)
    resolved = subprocess.check_output([sys.executable,"-B",here.parent/"linkedhead/cli.py",
                                        "rev-parse","--verify","HEAD"],cwd=base/"review",env=isolated)
    assert resolved==line==git("-C",other/"review","rev-parse","HEAD")
    print("MATCH attached review",resolved.strip().decode())
    def compare(label):
        actual = subprocess.check_output(
            [sys.executable,"-B",here.parent/"worktreelock/cli.py","worktree","list","--porcelain","-z"],
            cwd=repo,env=isolated)
        assert actual==git("worktree","list","--porcelain","-z")
        assert inventory(base)==inventory(other)
        print("MATCH",label,actual.count(b"\0\0"),"records")

    assert (admin/"locked").read_bytes()==b"hold for review\n"
    print("MATCH explicit reason, 16 marker bytes")
    compare("explicit")
    default = flags[:4]+["-b"]
    run(b"next",0,"later",default)
    git("-C",other/"repo",*default,"next",other/"later","HEAD")
    later = registry/"later/locked"
    assert later.read_bytes()==(other/"repo/.git/worktrees/later/locked").read_bytes()==b"added with --lock\n"
    print("MATCH default reason, 18 marker bytes")
    compare("both")
    for work in ("review","later"):
        subprocess.run([sys.executable,"-B",here.parent/"worktreeunlock/cli.py","worktree","unlock",work],
                       cwd=repo,env=isolated,check=True)
        git("-C",other/"repo","worktree","unlock",other/work)
        assert not (registry/work/"locked").exists()
        if work=="review":
            assert later.read_bytes()==b"added with --lock\n"
        compare("unlocked-"+work)
    assert git("show-ref")==git("-C",other/"repo","show-ref")
    print("PASS both locks removed independently and branch refs preserved")
    assert head.read_bytes()==primary and (basegit/"index").read_bytes()==initial
    assert (heads/"main").read_bytes()==line and not (basegit/"logs").exists()
    print("PASS primary HEAD, main and index preserved")
