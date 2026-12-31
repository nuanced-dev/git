"""Compare porcelain v1 in an isolated Git repository, including broken targets."""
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
    p = subprocess.run(args, input=data, capture_output=True, timeout=30)
    assert p.returncode == status, (args, p.returncode, p.stderr[:160])
    if status:
        assert not p.stdout
    return p.stdout


os.environ.update(GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL="/dev/null",GIT_INDEX_VERSION="2",GIT_OPTIONAL_LOCKS="0")
flags = ["--literal-pathspecs","status","--porcelain=v1","-z","-uno","--no-renames","--"]


def check(path, code):
    before = index.read_bytes()
    # Git can refresh stat data. Give it its own byte-identical copy.
    oracle = index.with_name("oracle-index")
    oracle.write_bytes(before)
    os.environ["GIT_INDEX_FILE"] = str(oracle.resolve())
    try:
        expected = run(git,*flags,path)
        if oracle.read_bytes() != before:
            print("Git refreshed its private index for",repr(path))
    finally:
        del os.environ["GIT_INDEX_FILE"]
    assert before == index.read_bytes()
    actual = run(sys.executable,resolver,*flags,path)
    assert actual == expected == (code+b" "+path+b"\0" if code else b""), (actual,expected)
    assert before == index.read_bytes()


def refuse(path):
    before = index.read_bytes()
    run(sys.executable,resolver,*flags,path,status=2)
    assert before == index.read_bytes()


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    run(git,"init","-q","-b","main","--object-format=sha1","--template=")
    index = Path(".git/index")
    raw = b"dir/\xff\t\n"
    Path("dir").mkdir()
    a = Path("a")
    nested = Path(os.fsdecode(raw))
    a.write_bytes(b"")
    nested.write_bytes(b"head")
    run(git,"add","-A")
    run(git,"commit","-qm","base")
    check(b"a",b"")
    a.write_bytes(b"\0")
    check(b"a",b" M")
    a.unlink()
    check(b"a",b" D")
    run(git,"add","a")
    check(b"a",b"D ")
    a.write_bytes(b"untracked again")
    check(b"a",b"D ")
    print("PASS clean, worktree M and D, staged D before and after recreation")
    nested.write_bytes(b"staged")
    run(git,"add","dir")
    check(raw,b"M ")
    nested.write_bytes(b"head")
    check(raw,b"MM")
    nested.unlink()
    check(raw,b"MD")
    print("PASS M, MM and MD for a nested raw name with tab and newline")
    new = Path("[new]")
    new.write_bytes(b"n")
    run(git,"add","--all","--",":(literal)[new]")
    check(b"[new]",b"A ")
    new.write_bytes(b"edited")
    check(b"[new]",b"AM")
    new.unlink()
    check(b"[new]",b"AD")
    print("PASS A, AM and AD with a literal bracketed name")
    for p in [b"dir",b"../a",b"absent"]:
        refuse(p)
    oid = run(git,"rev-parse",":dir/"+os.fsdecode(raw.split(b"/")[1])).strip().decode()
    (Path(".git/objects")/oid[:2]/oid[2:]).unlink()
    refuse(raw)
    for packet in [b"DM a",b"DDa",b" Afoo",b"R foo",b"??foo",b"M ",b"M /a",b"M a\0b",b"M a//b"]:
        run(candidate,data=packet,status=2)
    print("PASS 4 unsupported reads and 9 malformed status packets refused")
