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
    parent = commit(old,commit(empty))
    tip = commit(new,parent)
    git("update-ref","refs/heads/verified-git",parent)
    git("update-ref","refs/heads/main",tip)
    primary = (repo/".git/HEAD").read_bytes()
    import cli
    git("read-tree","HEAD")
    initial = (repo/".git/index").read_bytes()
    other = Path(tmp)/"reference"
    shutil.copytree(repo,other/"repo")
    basegit = repo/".git"
    heads = basegit/"refs/heads"
    refs = git("show-ref")
    root = base/"review"
    registry = basegit/"worktrees"
    admin = registry/"review"
    line = parent+b"\n"

    flags = ["worktree","add"]
    symbolic = b"ref: refs/heads/verified-git\n"
    def run(work="review",code=128,branch="verified-git"):
        r = subprocess.run([sys.executable,"-B",here/"cli.py",*flags,work,branch],
                           cwd=repo,env=isolated,capture_output=True,timeout=1800)
        assert (r.returncode,r.stdout)==(code,b""),r.stderr

    for bad in ("repo","../escape","-bad","a/b","a"*64,""):
        run(bad)
    for marker in (basegit/"packed-refs",heads/"verified-git.lock",basegit/"HEAD.lock"):
        marker.write_bytes(b"held")
        run()
        assert marker.read_bytes()==b"held"
        marker.unlink()
        assert git("show-ref")==refs
    head = basegit/"HEAD"
    for bad in ("main","missing","../main","-bad","a/b",""):
        run(branch=bad)
    ref = heads/"verified-git"
    for value in (new.encode()+b"\n",line[:-1]):
        ref.write_bytes(value)
        run()
    ref.write_bytes(line)
    assert git("show-ref")==refs and not registry.exists()
    print("PASS busy branch, missing branch, malformed ref, tree, packed refs and unsafe names refused")
    print("PASS held locks preserved")

    assert not registry.exists() and not root.exists()
    root.mkdir()
    (root/"keep").write_bytes(b"keep")
    run()
    assert git("show-ref")==refs and (root/"keep").read_bytes()==b"keep"
    (root/"keep").unlink()
    root.rmdir()
    root.symlink_to(repo)
    run()
    assert root.is_symlink() and git("show-ref")==refs
    root.unlink()
    admin.mkdir(parents=True)
    run()
    assert git("show-ref")==refs and not root.exists()
    admin.rmdir()
    print("PASS occupied worktree, symlink and reserved admin preserved refs")

    obj = cli.kernel(b"\0"+parent)
    raw = cli.load(basegit/"objects",obj)
    fields = [symbolic,b"verified-git",line,symbolic,obj,parent]
    assert subprocess.check_output([here/"candidate"],input=cli.packet(fields,raw))==old.encode()+b"\n"
    for i,value in [(3,primary),(2,tip+b"\n"),(3,line),(0,primary),(5,b"0"*40),(1,b"other")]:
        bad = fields.copy()
        bad[i] = value
        r = subprocess.run([here/"candidate"],input=cli.packet(bad,raw),capture_output=True)
        assert (r.returncode,r.stdout)==(2,b"")
    print("PASS crossed HEAD, wrong revision, digest and source refused")
    print("SOURCE verified checkout root",old)
    run(code=0)
    print("PASS candidate created attached HEAD, index and working files with Git off PATH")
    expected = other/"review"
    git("-C",other/"repo",*flags,expected,"verified-git")
    assert (admin/"HEAD").read_bytes()==symbolic==(other/"repo/.git/worktrees/review/HEAD").read_bytes()
    assert git("-C",root,"branch","--show-current")==b"verified-git\n"
    assert git("show-ref")==refs
    assert git("show-ref")==git("-C",other/"repo","show-ref")
    def inventory(parent):
        return git("-C",parent/"repo","worktree","list","--porcelain","-z").replace(os.fsencode(parent)+b"/",b"ROOT/")
    assert inventory(base)==inventory(other)
    assert git("-C",root,"rev-parse","HEAD^{tree}")==git("-C",expected,"rev-parse","HEAD^{tree}")==old.encode()+b"\n"
    print("MATCH attached HEAD, root tree and worktree listing")
    index = (admin/"index").read_bytes()
    rows = git("-C",root,"ls-files","-sz")
    assert rows==git("-C",expected,"ls-files","-sz") and rows.count(b"\0")==2336
    print("MATCH 2336 staged entries")
    def snapshot(directory):
        return {str(f.relative_to(directory)):(f.stat().st_mode & 0o777,f.read_bytes())
                for f in directory.rglob("*") if f.is_file() and f!=directory/".git"}
    files = snapshot(root)
    assert files==snapshot(expected) and len(files)==2336
    total = sum(len(body) for mode,body in files.values())
    assert total==36657934
    print("MATCH",len(files),"files",total,"bytes and permission bits")
    alternate = Path(tmp)/"oracle-index"
    alternate.write_bytes(index)
    subprocess.run(["/git/git","diff","--quiet","--"],cwd=root,check=True,
                   env=dict(os.environ,GIT_INDEX_FILE=str(alternate)))
    print("PASS Git diff --quiet on the full checkout")
    run()
    run("second")
    assert not (base/"second").exists() and git("show-ref")==refs
    assert (admin/"index").read_bytes()==index and files==snapshot(root)
    assert head.read_bytes()==primary and (basegit/"index").read_bytes()==initial
    assert (heads/"main").read_bytes()==tip+b"\n" and ref.read_bytes()==line and not (basegit/"logs").exists()
    print("PASS repeats refused and primary HEAD, main and both indexes preserved")
