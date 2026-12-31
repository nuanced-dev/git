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

    def run(branch=name,code=128,revision="HEAD~1"):
        r = subprocess.run([sys.executable,"-B",here/"cli.py","branch",branch,revision],
                           cwd=repo,env=isolated,capture_output=True)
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

    for revision in ("HEAD~3","HEAD~32","HEAD~-1","HEAD~1:foo"):
        run(revision=revision)
        assert not target.exists() and not lock.exists()
    print("PASS excessive and malformed depths refused")
    chain = cli.history(basegit/"objects",line,1)
    parent = git("rev-parse","HEAD~1")
    assert parent!=line
    for args in [(primary,b"main",name,line,chain),
                 (primary,b"main",b"main",parent,chain),
                 (primary,b"other",name,parent,chain),
                 (primary,b"main",name,parent[:-1],chain),
                 (primary,b"main",name,parent,bytes([0])+chain[1:]),
                 (primary,b"main",name,parent,chain[:-1]+bytes([chain[-1]^1]))]:
        r = subprocess.run([here/"candidate"],input=cli.packet(*args),capture_output=True)
        assert (r.returncode,r.stdout)==(2,b"")
    print("PASS wrong revision, same name, wrong source, missing LF, false depth and changed frame refused")
    for depth,branch in [(1,name),(0,b"tip-copy"),(2,b"root-copy")]:
        revision = f"HEAD~{depth}"
        run(branch,0,revision)
        assert git("-C",other/"repo","branch",branch,revision)==b""
        ref = Path(".git/refs/heads")/branch.decode()
        expected = git("rev-parse",revision)
        assert (repo/ref).read_bytes()==expected==(other/"repo"/ref).read_bytes()
        assert git("show-ref")==git("-C",other/"repo","show-ref")
        print("MATCH",branch.decode(),revision,expected.strip().decode(),"41 bytes")
    run(revision="HEAD~0")
    assert not lock.exists() and target.read_bytes()==parent
    print("PASS repeated creation refused without changing the ref")

    flags = ["worktree","add","--no-checkout"]
    subprocess.run([sys.executable,"-B",here.parent/"linkedattach/cli.py",*flags,"review",name],
                   cwd=repo,env=isolated,check=True)
    git("-C",other/"repo",*flags,other/"review",name)
    def inventory(root):
        return git("-C",root/"repo","worktree","list","--porcelain","-z").replace(os.fsencode(root)+b"/",b"ROOT/")
    assert inventory(base)==inventory(other)
    resolved = subprocess.check_output([sys.executable,"-B",here.parent/"linkedhead/cli.py",
                                        "rev-parse","--verify","HEAD"],cwd=base/"review",env=isolated)
    assert resolved==parent==git("-C",other/"review","rev-parse","HEAD")
    assert git("-C",base/"review","rev-parse","HEAD^{tree}").strip()==old.encode()
    print("MATCH attached review",resolved.strip().decode())
    assert head.read_bytes()==primary and (basegit/"index").read_bytes()==initial
    assert (heads/"main").read_bytes()==line and not (basegit/"logs").exists()
    print("PASS primary HEAD, main and index preserved")
