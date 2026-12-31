"""Compare unstaged name-status in an isolated Git repository, including broken targets."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

git = "/git/git"
resolver = Path("diff.py").resolve()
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
flags = ["--literal-pathspecs","diff","--no-renames","--name-status","-z","--"]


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
    assert actual == expected == (code+b"\0"+path+b"\0" if code else b""), (actual,expected)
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
    empty = Path("empty")
    big = Path("[x]")
    nested = Path(os.fsdecode(raw))
    a.write_bytes(b"base")
    empty.touch()
    big.write_bytes(b"x"*9999)
    nested.write_bytes(b"\0binary")
    run(git,"add","-A")
    run(git,"commit","-qm","base")
    for key in [b"a",b"empty",b"[x]",raw]:
        check(key,b"")
    empty.write_bytes(b"\0")
    check(b"empty",b"M")
    empty.unlink()
    check(b"empty",b"D")
    empty.touch()
    check(b"empty",b"")
    print("PASS 7 Git comparisons including an empty blob, deletion and restoration")
    a.write_bytes(b"staged")
    run(git,"add","a")
    check(b"a",b"")
    a.write_bytes(b"base")
    check(b"a",b"M")
    a.write_bytes(b"staged")
    check(b"a",b"")
    big.write_bytes(b"x"*9998+b"y")
    check(b"[x]",b"M")
    nested.write_bytes(b"\0Binary")
    check(raw,b"M")
    Path("dir").rename("gone")
    check(raw,b"D")
    print("PASS 6 more Git comparisons including a last-byte edit at 9999 bytes")
    Path("dir").symlink_to("gone")
    refuse(raw)
    Path("dir").unlink()
    Path("gone").rename("dir")
    Path("dir/.git").touch()
    refuse(raw)
    a.unlink()
    a.symlink_to("empty")
    refuse(b"a")
    a.unlink()
    os.mkfifo(a)
    refuse(b"a")
    a.unlink()
    a.mkdir()
    refuse(b"a")
    a.rmdir()
    a.write_bytes(b"a"*10000)
    refuse(b"a")
    a.write_bytes(b"staged")
    a.chmod(0o755)
    refuse(b"a")
    a.unlink()
    refuse(b"missing")
    refuse(b"../a")
    check(b"a",b"D")
    oid = run(git,"rev-parse",":a").strip().decode()
    target = Path(".git/objects")/oid[:2]/oid[2:]
    target.unlink()
    refuse(b"a")
    target.write_bytes(b"broken")
    refuse(b"a")
    print("PASS Git deletion matched, missing and corrupt staged blobs refused")
    for packet in [b"\0\0\0x",b"\2\0\0",b"\1\0\0"+bytes(10000),b"\1\x27\x10"+bytes(10000)]:
        run(candidate,data=packet,status=2)
    print("PASS 9 path and mode checks plus 4 invalid comparison packets")
