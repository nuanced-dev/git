"""Compare tracked status across the first commit in a disposable repository."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

git = "/git/git"
resolver = Path("status.py").resolve()
candidate = resolver.with_name("candidate")
for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]
os.environ.update(GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="test@example.org",
                  GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="test@example.org",
                  GIT_AUTHOR_DATE="1117148400 +0000", GIT_COMMITTER_DATE="1117148400 +0000")


def run(*args, data=b"", status=0):
    p = subprocess.run(args, input=data, capture_output=True, timeout=240)
    assert p.returncode == status, (args, p.returncode, p.stderr[:160])
    if status:
        assert not p.stdout
    return p.stdout


os.environ.update(GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL="/dev/null",GIT_INDEX_VERSION="2",GIT_OPTIONAL_LOCKS="0")
flags = ["status","--porcelain=v1","-z","-uno","--no-renames"]
initializer = resolver.parent.parent/"initrepo/init.py"


def snapshot():
    return index.read_bytes() if index.exists() else None


def compare(expected):
    old = snapshot()
    oracle = directory/"oracle-index"
    if old is not None:
        oracle.write_bytes(old)
    os.environ["GIT_INDEX_FILE"] = str(oracle.resolve())
    try:
        assert run(git,*flags) == expected
    finally:
        del os.environ["GIT_INDEX_FILE"]
        oracle.unlink(missing_ok=True)
    assert snapshot() == old
    assert run(sys.executable,resolver,*flags) == expected
    assert snapshot() == old


def refuse():
    old = snapshot()
    run(sys.executable,resolver,*flags,status=2)
    assert snapshot() == old


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    run(sys.executable,initializer,"init","-b","main","repo")
    os.chdir("repo")
    directory = Path(".git")
    index = directory/"index"
    branch = directory/"refs/heads/main"
    head = directory/"HEAD"
    symbolic = head.read_bytes()
    assert not index.exists() and not branch.exists()
    compare(b"")
    Path("new").write_bytes(b"raw")
    compare(b"")
    run(git,"read-tree","--empty")
    compare(b"")
    print("PASS fresh candidate init, untracked-only and empty index match Git")
    index.write_bytes(b"broken")
    refuse()
    index.unlink()
    raw = b"dir/\xff\t\n"
    Path("dir").mkdir()
    nested = Path(os.fsdecode(raw))
    nested.write_bytes(b"\0")
    Path("a").touch()
    run(git,"add","-A")
    compare(b"A  a\0A  "+raw+b"\0A  new\0")
    nested.unlink()
    Path("new").write_bytes(b"edited")
    mixed = b"A  a\0AD "+raw+b"\0AM new\0"
    compare(mixed)
    print("PASS A, AD and AM before the first commit including a raw path")
    for data in [b"",b"bad",b"ref: refs/heads/other\n",b"1"*40+b"\n"]:
        branch.write_bytes(data)
        refuse()
    branch.unlink()
    branch.symlink_to("missing")
    refuse()
    branch.unlink()
    for name in ["packed-refs","commondir","reftable"]:
        (directory/name).touch()
        refuse()
        (directory/name).unlink()
    head.write_bytes(b"ref: refs/heads/../bad\n")
    refuse()
    head.write_bytes(symbolic)
    branch.parent.rename(directory/"saved")
    refuse()
    (directory/"saved").rename(branch.parent)
    print("PASS 11 invalid repository states refused without output")
    run(git,"commit","-qm","first")
    expected = b" D "+raw+b"\0 M new\0"
    compare(expected)
    run(git,"update-ref","--no-deref","HEAD","HEAD")
    compare(expected)
    print("PASS first commit and detached HEAD preserve unstaged changes")
    for present,h,line in [(0,symbolic,b"bad"),(1,head.read_bytes(),branch.read_bytes())]:
        run(candidate,data=bytes([present,len(h)])+h+line,status=2)
    print("PASS inconsistent observations refused")
