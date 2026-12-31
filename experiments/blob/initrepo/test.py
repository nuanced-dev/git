"""Compare pristine files and Git discovery in disposable directories."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]
os.environ.update(GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL="/dev/null",GIT_EXEC_PATH="/git")
driver = Path("init.py").resolve()


def git(root,*args):
    return subprocess.run(["/git/git",*args],cwd=root,capture_output=True,check=True).stdout


def init(branch,leaf,status=0):
    proc = subprocess.run([sys.executable,driver,"init","-b",branch,leaf],
                          cwd=parent,capture_output=True,env={"PATH":"/nonexistent"})
    assert proc.returncode == status and not proc.stdout,proc.stderr


def contents(root):
    return {str(f.relative_to(root)):None if f.is_dir() else f.read_bytes()
            for f in root.rglob("*")}


with tempfile.TemporaryDirectory() as tmp:
    parent = Path(tmp)
    for i,name in enumerate(("a","main","topic-42","x"*63)):
        repo = parent/f"candidate{i}"
        oracle = parent/f"git{i}"
        init(name,repo.name)
        assert not git(parent,"init","-q","--template=","-b",name,"--object-format=sha1",oracle.name)
        git(oracle,"config","core.logAllRefUpdates","false")
        assert contents(repo) == contents(oracle)
        assert repo.stat().st_mode & 0o077 == 0
        for args in (("rev-parse","--is-inside-work-tree"),("rev-parse","--show-object-format"),
                     ("symbolic-ref","HEAD"),("status","--porcelain=v2","--branch"),
                     ("fsck","--strict")):
            assert git(repo,*args) == git(oracle,*args)
        assert git(repo,"symbolic-ref","HEAD") == b"refs/heads/"+name.encode()+b"\n"
        print(f"branch {name[:10]:10}  length {len(name):2}  HEAD {(repo/'.git/HEAD').stat().st_size:2} bytes")
    print("PASS 4 pristine layouts and 20 Git command comparisons")
    for name in ("","A","topic/sub","-x","x.lock","a_b","x"*64,"x\n","a..b"):
        init(name,"invalid",2)
        assert not (parent/"invalid").exists()
    print("PASS 9 invalid or unsupported branches created nothing")
    before = contents(repo)
    link = parent/"alias"
    link.symlink_to(repo)
    for leaf in (repo.name,"alias","..",".",".git","a/b","/absolute",""):
        init("new",leaf,2)
    assert link.is_symlink() and contents(repo) == before
    assert not (parent/".git").exists() and not (parent/"a").exists()
    print("PASS existing repository, symlink and invalid destinations refused")
    procs = [subprocess.Popen([sys.executable,driver,"init","-b",n,"race"],cwd=parent)
             for n in ("one","two")]
    codes = [p.wait(timeout=30) for p in procs]
    assert sorted(codes) == [0,2]
    assert git(parent/"race","symbolic-ref","--short","HEAD").strip() == (b"one",b"two")[codes.index(0)]
    print("PASS exactly one concurrent initializer won")
