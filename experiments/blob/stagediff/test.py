"""Compare staged name-status in an isolated Git repository, including broken targets."""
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


os.environ.update(GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL="/dev/null",GIT_INDEX_VERSION="2")
flags = ["--literal-pathspecs","diff","--cached","--no-renames","--name-status","-z","--"]


def check(path, code):
    before = index.read_bytes()
    expected = run(git,*flags,path)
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
    for name in [b"a",b"a.c",b"deleted",b"dir/a",raw,b"[x]"]:
        Path(os.fsdecode(name)).write_bytes(name)
    run(git,"add","-A")
    run(git,"commit","-qm","base")
    for name in [b"a",b"dir/a",b"absent"]:
        check(name,b"")
    Path("deleted").unlink()
    Path("new").write_bytes(b"deleted")
    Path("dir/b").write_bytes(b"")
    for name in [b"a",raw,b"[x]"]:
        Path(os.fsdecode(name)).write_bytes(b"\0changed")
    run(git,"add","-A")
    Path("a").write_bytes(b"a")
    Path("a.c").unlink()
    Path("new").unlink()
    for name,code in [(b"a",b"M"),(b"a.c",b""),(b"deleted",b"D"),(b"new",b"A"),
                      (b"dir/a",b""),(b"dir/b",b"A"),(raw,b"M"),(b"[x]",b"M")]:
        check(name,code)
    print("PASS 11 Git comparisons across additions, modifications, deletions and no change")
    print("PASS later edits, removals and a raw nested name preserve staged results")
    for path in [b"dir",b"../a",b"dir//a"]:
        refuse(path)
    old = index.read_bytes()
    index.write_bytes(old[:-1]+bytes([old[-1]^1]))
    refuse(b"a")
    index.write_bytes(old)
    for rev,key in [("HEAD:deleted",b"deleted"),(":a",b"a"),("HEAD:dir",raw)]:
        oid = run(git,"rev-parse",rev).strip().decode()
        target = Path(".git/objects")/oid[:2]/oid[2:]
        data = target.read_bytes()
        target.unlink()
        refuse(key)
        target.write_bytes(b"bad")
        refuse(key)
        target.write_bytes(data)
    print("PASS directory, invalid paths, checksum and 6 broken object checks")
    for width in (1,39,41):
        run(candidate,data=bytes([width])+bytes(width),status=2)
        run(candidate,data=bytes([0])+bytes(width),status=2)
    print("PASS 6 malformed ID widths refused")
