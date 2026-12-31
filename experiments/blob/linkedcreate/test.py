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
    flags = ["worktree","add","--detach","--no-checkout"]

    def run(name,oid,code=0):
        r = subprocess.run([sys.executable,"-B",here/"cli.py",*flags,name,oid],
                           cwd=repo,env=isolated,capture_output=True)
        assert (r.returncode,r.stdout)==(code,b""),r.stderr

    def normalized(data,root):
        return data.replace(os.fsencode(root)+b"/",b"ROOT/")

    def inventory(root):
        return normalized(git("-C",root/"repo","worktree","list","--porcelain","-z"),root)

    def metadata(root,name):
        admin = root/"repo/.git/worktrees"/name
        assert set(f.name for f in (root/name).iterdir())=={".git"}
        assert not (admin/"index").exists()
        assert (admin/"refs").is_dir() and not list((admin/"refs").iterdir())
        return {k:normalized(f.read_bytes(),root) for k,f in
                [(".git",root/name/".git")]+[(p.name,p) for p in admin.iterdir() if p.name!="refs"]}

    registry = repo/".git/worktrees"
    run("../escape",tip,128)
    run("missing",b"0"*40,128)
    run("tree",new,128)
    run("blob",git("rev-parse","HEAD:blob/trees/src/lib.rt").strip(),128)
    assert not registry.exists() and list(base.iterdir())==[repo]
    print("PASS traversal, absent object, tree and blob refused before creation")
    for name,oid in [("review",tip),("prior",git("rev-parse","HEAD~1").strip())]:
        run(name,oid)
        root = base/name
        line = subprocess.check_output([sys.executable,"-B",here.parent/"linkedhead/cli.py",
                                        "rev-parse","--verify","HEAD"],cwd=root,env=isolated)
        assert line==oid+b"\n"==git("-C",root,"rev-parse","--verify","HEAD")
        git("-C",other/"repo",*flags,other/name,oid)
        data = metadata(base,name)
        expected = metadata(other,name)
        assert data==expected,(list(data),list(expected))
        assert inventory(base)==inventory(other)
        print("MATCH",name,"detached",oid.decode())
        print("MATCH",len(data),"metadata files and",inventory(base).count(b"worktree "),"worktree records")
        run(name,oid,128)
        assert metadata(base,name)==data

    (base/"occupied").mkdir()
    run("occupied",tip,128)
    assert not (registry/"occupied").exists()
    (base/"link").symlink_to(base/"occupied")
    run("link",tip,128)
    assert not (registry/"link").exists()
    (registry/"reserved").mkdir()
    run("reserved",tip,128)
    assert not (base/"reserved").exists()
    print("PASS repeats, occupied directory, symlink and reserved admin refused")
    a = os.fsencode(registry/"review")
    m = os.fsencode(base/"review/.git")
    fields = [b"gitdir: "+a+b"\n",m+b"\n",a,m,b"../..\n"]
    assert subprocess.check_output([here/"candidate"],input=cli.packet(fields,tip))==tip+b"\n"
    for i in range(6):
        values = fields+[tip]
        values[i] = values[i][:-1]+b"!"
        bad = subprocess.run([here/"candidate"],input=cli.packet(values[:5],values[5]),capture_output=True)
        assert (bad.returncode,bad.stdout)==(2,b"")
    print("PASS six altered fields refused without output")
    assert (repo/".git/HEAD").read_bytes()==primary and git("rev-parse","HEAD").strip()==tip
    assert (repo/".git/index").read_bytes()==initial
    print("PASS primary HEAD and index unchanged")
