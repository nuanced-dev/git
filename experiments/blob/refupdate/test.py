"""Compare conditional branch updates with a separate compiled Git repository."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

for k in list(os.environ):
    if k.startswith("GIT_"):
        del os.environ[k]
os.environ.update(GIT_EXEC_PATH="/git",GIT_CONFIG_GLOBAL="/dev/null",GIT_CONFIG_NOSYSTEM="1")
for role in ("AUTHOR","COMMITTER"):
    for key,value in (("NAME","Test"),("EMAIL","test@example.org"),("DATE","1117148400 +0000")):
        os.environ[f"GIT_{role}_{key}"] = value
from unittest.mock import patch
import update

driver = Path("update.py").resolve()
ref = b"refs/heads/topic"


def call(root,*args):
    return subprocess.run(args,cwd=root,input=b"",capture_output=True,timeout=30)


def git(root,*args):
    proc = call(root,"/git/git",*args)
    assert proc.returncode == 0,proc.stderr
    return proc.stdout.strip()


def invoke(new,old,name=ref):
    return call(repo,sys.executable,driver,"update-ref",name,new,old)


def compare(label,new,old,success):
    candidate = invoke(new,old)
    reference = call(oracle,"/git/git","update-ref",ref,new,old)
    assert (candidate.returncode == 0) == success, candidate.stderr
    assert (reference.returncode == 0) == success, reference.stderr
    assert candidate.returncode == reference.returncode
    assert candidate.stdout == reference.stdout == b""
    other = oracle/".git/refs/heads/topic"
    assert branch.exists() == other.exists()
    if branch.exists():
        assert branch.read_bytes() == other.read_bytes()
        assert git(repo,"rev-parse",ref) == git(oracle,"rev-parse",ref)
    print(f"{label:15} candidate {candidate.returncode}   Git {reference.returncode}")


with tempfile.TemporaryDirectory() as tmp:
    repo,oracle = Path(tmp)/"candidate",Path(tmp)/"oracle"
    for root in (repo,oracle):
        root.mkdir()
        git(root,"init","-q","--object-format=sha1")
        git(root,"config","core.logAllRefUpdates","false")
        tree = git(root,"mktree")
        a = git(root,"commit-tree",tree,"-m","root")
        b = git(root,"commit-tree",tree,"-p",a,"-m","next")
    gitdir = repo/".git"
    branch = gitdir/"refs/heads/topic"
    lock = branch.with_suffix(".lock")
    zero = update.ZERO
    compare("missing old",b,a,False)
    compare("create",a,zero,True)
    compare("create again",b,zero,False)
    compare("advance",b,a,True)
    compare("stale",a,a,False)
    compare("unchanged",b,b,True)
    compare("wrong type",tree,b,False)
    compare("missing new",b"1"*40,b,False)
    compare("restore",a,b,True)
    print("PASS 9 exit codes match Git and leave identical branch state")

    before = branch.read_bytes()
    lock.write_bytes(b"other")
    assert invoke(b,a).returncode and lock.read_bytes() == b"other"
    assert call(repo,"/git/git","update-ref",ref,b,a).returncode
    assert branch.read_bytes() == before
    lock.unlink()
    def failure(*args,**kwargs):
        raise OSError("injected failure")
    for op in ("write","fsync","replace"):
        with patch.object(os,op,failure):
            try:
                update.update(gitdir,b"topic",b,a)
            except OSError:
                pass
            else:
                raise AssertionError(op)
        assert branch.read_bytes() == before and not lock.exists()
    print("PASS foreign lock and three pre-rename failures preserve the old ID")

    for name in (b"../topic",b"x/y",b"a.lock",b"Upper",b"x"*64):
        assert invoke(b,a,b"refs/heads/"+name).returncode
    for marker in ("packed-refs","logs"):
        (gitdir/marker).touch()
        assert invoke(b,a).returncode
        (gitdir/marker).unlink()
    assert branch.read_bytes() == before
    for line in (b"",a,a+b"\r\n",b"ref: refs/heads/main\n",a.upper()+b"\n"):
        branch.write_bytes(line)
        assert invoke(b,zero).returncode and invoke(b,a).returncode
        assert branch.read_bytes() == line and not lock.exists()
    branch.unlink()
    target = repo/"outside"
    target.write_bytes(before)
    branch.symlink_to(target)
    assert invoke(b,a).returncode and target.read_bytes() == before and branch.is_symlink()
    branch.unlink()
    lock.symlink_to(target)
    assert invoke(b,zero).returncode and lock.is_symlink() and target.read_bytes() == before
    lock.unlink()
    print("PASS unsupported names, packed refs, logs, bad lines and symlinks refused")

    procs = [subprocess.Popen([sys.executable,driver,"update-ref",ref,oid,zero],cwd=repo)
             for oid in (a,b)]
    results = [p.wait(timeout=30) for p in procs]
    assert sorted(results) == [0,128] and not lock.exists()
    assert git(repo,"rev-parse",ref) == (a,b)[results.index(0)]
    print("PASS exactly one of two create-only writers won")
