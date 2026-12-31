"""Check literal index restoration in an isolated Git repository, including broken targets."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

git = "/git/git"
resolver = Path("restore.py").resolve()
candidate = resolver.with_name("candidate")
for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]
os.environ.update(GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="test@example.org",
                  GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="test@example.org",
                  GIT_AUTHOR_DATE="1117148400 +0000", GIT_COMMITTER_DATE="1117148400 +0000")


def run(*args, data=b"", status=0):
    p = subprocess.run(args, input=data, capture_output=True, timeout=30)
    assert p.returncode == status, (args, p.returncode, p.stderr[:160])
    if status:
        assert not p.stdout
    return p.stdout


os.environ.update(GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL="/dev/null",GIT_INDEX_VERSION="2")
import restore
from unittest.mock import patch

os.environ["GIT_EXEC_PATH"] = "/git"
flags = ["--literal-pathspecs","restore","--staged","--"]


def worktree():
    return {p:p.read_bytes() for p in Path(".").rglob("*")
            if p.parts[0] != ".git" and p.is_file()}


def check(path,status=0):
    old,files = index.read_bytes(),worktree()
    oracle.write_bytes(old)
    env = dict(os.environ,GIT_INDEX_FILE=str(oracle))
    ref = subprocess.run([git,*flags,path],capture_output=True,env=env)
    assert ref.returncode == status and worktree() == files, (path,ref)
    assert run(sys.executable,resolver,*flags,path,status=status) == ref.stdout == b""
    assert worktree() == files
    if status:
        assert index.read_bytes() == old
    clone.write_bytes(index.read_bytes())
    for args in [["ls-files","--stage","-z"],["write-tree"]]:
        a,b = [subprocess.run([git,*args],check=True,capture_output=True,
                              env=dict(os.environ,GIT_INDEX_FILE=str(f))).stdout
               for f in (clone,oracle)]
        assert a == b


def reject(path):
    old,files = index.read_bytes(),worktree()
    run(sys.executable,resolver,*flags,path,status=128)
    assert index.read_bytes() == old and worktree() == files


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    oracle,clone = root/"oracle",root/"clone"
    (root/"repo").mkdir()
    os.chdir(root/"repo")
    run(git,"init","-q","-b","main","--object-format=sha1","--template=")
    index,lock = Path(".git/index"),Path(".git/index.lock")
    raw = b"dir/\xff\t\n"
    Path("dir").mkdir()
    for name in [b"a",b"a.c",b"deleted",raw,b"[x]",b"sibling"]:
        Path(os.fsdecode(name)).write_bytes(name)
    run(git,"add","-A")
    run(git,"commit","-qm","base")
    Path("deleted").unlink()
    Path("new").write_bytes(b"")
    for name in [b"a",raw,b"[x]",b"sibling"]:
        Path(os.fsdecode(name)).write_bytes(b"\0staged")
    run(git,"add","-A")
    Path("a").write_bytes(b"later")
    Path("new").write_bytes(b"still here")
    Path("a.c").unlink()
    for name in [b"a",raw,b"deleted",b"new",b"a.c",b"[x]"]:
        check(name)
    assert run(git,"show",":sibling","--") == b"\0staged"
    print("PASS 6 Git listings and tree IDs, including a raw name and literal brackets")
    check(b"absent",1)
    print("PASS missing from both exits 1, worktree and unrelated staged edit preserved")
    lock.write_bytes(b"held")
    reject(b"sibling")
    assert lock.read_bytes() == b"held"
    lock.unlink()
    install = restore.install
    def compete(*args):
        run(git,"add","a")
        winner = index.read_bytes()
        try:
            return install(*args)
        finally:
            assert index.read_bytes() == winner
    with patch.object(restore,"install",side_effect=compete) as call:
        try:
            restore.restore(Path(".git"),b"sibling")
        except ValueError:
            pass
        else:
            raise AssertionError("stale write")
        assert call.call_count == 1 and not lock.exists()
    print("PASS lock contention and stale index preserve the competing writer")
    for name in [b"dir",b"../a",b".git/HEAD"]:
        reject(name)
    oid = run(git,"rev-parse","HEAD:sibling").strip().decode()
    obj = Path(".git/objects")/oid[:2]/oid[2:]
    saved = obj.read_bytes()
    obj.unlink()
    reject(b"sibling")
    obj.write_bytes(b"corrupt")
    reject(b"sibling")
    obj.write_bytes(saved)
    print("PASS missing and corrupt HEAD blobs cannot trigger index removal")
