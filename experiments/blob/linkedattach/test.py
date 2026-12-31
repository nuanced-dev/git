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
    parent = git("rev-parse","HEAD~1").strip()
    for branch,oid in [("verified-git",tip),("previous",parent),("spare",tip)]:
        git("update-ref","refs/heads/"+branch,oid)
    refs = git("show-ref")
    other = Path(tmp)/"reference"
    shutil.copytree(repo,other/"repo")
    flags = ["worktree","add","--no-checkout"]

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
    run("../escape","spare",128)
    run("missing","absent",128)
    run("primary","main",128)
    run("bad","../main",128)
    heads = repo/".git/refs/heads"
    lock = heads/"spare.lock"
    lock.write_bytes(b"held")
    run("locked","spare",128)
    assert lock.read_bytes()==b"held"
    lock.unlink()
    print("PASS held branch lock preserved")
    (heads/"alias").symlink_to(heads/"spare")
    run("alias","alias",128)
    (heads/"alias").unlink()
    (heads/"wrong").write_text(new+"\n")
    run("wrong","wrong",128)
    (heads/"wrong").unlink()
    assert not registry.exists() and list(base.iterdir())==[repo]
    print("PASS primary branch, missing ref, traversal, symlink and tree refused")
    for name,branch,oid in [("review","verified-git",tip),("prior","previous",parent)]:
        run(name,branch)
        root = base/name
        line = subprocess.check_output([sys.executable,"-B",here.parent/"linkedhead/cli.py",
                                        "rev-parse","--verify","HEAD"],cwd=root,env=isolated)
        assert line==oid+b"\n"==git("-C",root,"rev-parse","--verify","HEAD")
        git("-C",other/"repo",*flags,other/name,branch)
        data = metadata(base,name)
        expected = metadata(other,name)
        assert data==expected,(list(data),list(expected))
        assert inventory(base)==inventory(other)
        print("MATCH",name,branch,oid.decode())
        print("MATCH",len(data),"metadata files and",inventory(base).count(b"worktree "),"worktree records")
        run(name,"spare",128)
        run("duplicate",branch,128)
        assert not (base/"duplicate").exists() and not (registry/"duplicate").exists()
        assert git("-C",root,"branch","--show-current")==branch.encode()+b"\n"
        assert metadata(base,name)==data

    print("PASS branches already checked out by siblings refused")
    state = registry/"review/rebase-merge"
    state.mkdir()
    run("busy","spare",128)
    state.rmdir()
    assert not (base/"busy").exists() and not (registry/"busy").exists()
    print("PASS active rebase marker refused")
    (base/"occupied").mkdir()
    run("occupied","spare",128)
    assert not (registry/"occupied").exists()
    (base/"link").symlink_to(base/"occupied")
    run("link","spare",128)
    assert not (registry/"link").exists()
    (registry/"reserved").mkdir()
    run("reserved","spare",128)
    assert not (base/"reserved").exists()
    print("PASS repeats, occupied directory, symlink and reserved admin refused")
    a = os.fsencode(registry/"review")
    m = os.fsencode(base/"review/.git")
    fields = [b"gitdir: "+a+b"\n",m+b"\n",a,m,b"../..\n"]
    fields.extend([b"ref: refs/heads/verified-git\n",b"verified-git"])
    line = tip+b"\n"
    assert subprocess.check_output([here/"candidate"],input=cli.packet(fields,line))==b""
    mismatch = fields[:-1]+[b"previous"]
    assert subprocess.run([here/"candidate"],input=cli.packet(mismatch,line)).returncode==2
    for i in range(8):
        values = fields+[line]
        values[i] = values[i][:-1]+b"!"
        bad = subprocess.run([here/"candidate"],input=cli.packet(values[:7],values[7]),capture_output=True)
        assert (bad.returncode,bad.stdout)==(2,b"")
    print("PASS wrong branch and eight altered fields refused without output")
    assert (repo/".git/HEAD").read_bytes()==primary and git("rev-parse","HEAD").strip()==tip
    assert (repo/".git/index").read_bytes()==initial
    assert refs==git("show-ref")
    print("PASS primary HEAD, index and loose branches unchanged")
