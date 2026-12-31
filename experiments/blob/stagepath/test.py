"""Exercise literal staging in a temporary SHA-1 repository."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch
import stage

for k in list(os.environ):
    if k.startswith("GIT_"):
        del os.environ[k]
os.environ["GIT_INDEX_VERSION"] = "2"


def git(*args, alternate=None):
    env = dict(os.environ)
    if alternate:
        env["GIT_INDEX_FILE"] = str(alternate)
    return subprocess.run(["/git/git",*args],capture_output=True,env=env)


def run(p):
    return subprocess.run([sys.executable,stage.__file__,"add","--",p],capture_output=True)


def compare(p, code=0):
    old = index.read_bytes() if index.exists() else None
    if old is not None:
        oracle.write_bytes(old)
    actual = run(p)
    expected = git("--literal-pathspecs","add","--",p,alternate=oracle)
    assert actual.returncode == expected.returncode == code, (p,actual,expected)
    assert actual.stdout == expected.stdout == b""
    if code:
        assert index.read_bytes() == old
    else:
        for alt in (None,oracle):
            listing = git("ls-files","--stage","-z",alternate=alt)
            assert not listing.returncode
            if alt is None:
                rows = listing.stdout
            else:
                assert rows == listing.stdout
        clone.write_bytes(index.read_bytes())
        trees = [git("write-tree",alternate=f) for f in (clone,oracle)]
        assert all(t.returncode == 0 for t in trees) and trees[0].stdout == trees[1].stdout


def refuse(p):
    old = index.read_bytes()
    assert run(p).returncode and index.read_bytes() == old


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    oracle,clone = root/"oracle",root/"clone"
    (root/"repo").mkdir()
    os.chdir(root/"repo")
    assert not git("init","-q","--object-format=sha1").returncode
    index,lock = Path(".git/index"),Path(".git/index.lock")
    Path("other").write_bytes(b"saved")
    compare("other")
    Path("other").write_bytes(b"unstaged")
    raw = b"d/\xff*"
    path = Path(os.fsdecode(raw))
    path.parent.mkdir()
    path.write_bytes(b"")
    compare(raw)
    path.write_bytes(b"\0binary\xff")
    compare(raw)
    path.unlink()
    compare(raw)
    compare(raw,128)
    print("PASS empty, modified, deleted and absent raw name with independent Git index")
    path.write_bytes(b"x"*9999)
    compare(raw)
    path.unlink()
    path.parent.rmdir()
    compare(raw)
    print("PASS recreate at 9999 bytes and stage deletion through missing directory")
    other = Path("other")
    other.unlink()
    lock.write_bytes(b"held")
    refuse("other")
    assert lock.read_bytes() == b"held"
    lock.unlink()
    original = index.read_bytes()
    def compete(*args):
        Path("extra").write_bytes(b"racer")
        assert not git("add","extra").returncode
        return None
    with patch.object(stage,"worktree",compete):
        try:
            stage.add(".",b"other")
        except ValueError:
            pass
        else:
            raise AssertionError("stale")
    assert index.read_bytes() != original
    assert git("ls-files","-z").stdout == b"extra\0other\0"
    print("PASS stale deletion and foreign lock preserve the competing writer")
    other.symlink_to("absent")
    refuse("other")
    other.unlink()
    other.mkdir()
    refuse("other")
    other.rmdir()
    other.write_bytes(b"x"*10000)
    refuse("other")
    other.chmod(0o755)
    other.write_bytes(b"x")
    refuse("other")
    other.unlink()
    for p in ["../absent",".git/index","a//b"]:
        refuse(p)
    compare("other")
    compare("extra")
    assert not lock.exists()
    print("PASS 8 matching Git listings and tree IDs, 1 matching fatal exit, 7 exclusions")
