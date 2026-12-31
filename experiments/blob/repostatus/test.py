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
    p = subprocess.run(args, input=data, capture_output=True, timeout=240)
    assert p.returncode == status, (args, p.returncode, p.stderr[:160])
    if status:
        assert not p.stdout
    return p.stdout


os.environ.update(GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL="/dev/null",GIT_INDEX_VERSION="2",GIT_OPTIONAL_LOCKS="0")
flags = ["status","--porcelain=v1","-z","-uno","--no-renames"]


def report(expected):
    before = index.read_bytes()
    oracle = index.with_name("oracle-index")
    oracle.write_bytes(before)
    os.environ["GIT_INDEX_FILE"] = str(oracle.resolve())
    try:
        reference = run(git,*flags)
    finally:
        del os.environ["GIT_INDEX_FILE"]
    assert reference == expected, reference
    assert index.read_bytes() == before
    assert run(sys.executable,resolver,*flags) == reference
    assert index.read_bytes() == before


def packet(pair, path):
    return pair+len(path).to_bytes(2,"big")+path


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    run(git,"init","-q","-b","main","--object-format=sha1","--template=")
    index = Path(".git/index")
    run(git,"hash-object","-w","-t","tree","--stdin")
    run(git,"read-tree","--empty")
    run(git,"commit","-q","--allow-empty","-m","empty")
    report(b"")
    raw = b"dir/\xff\t\n"
    Path("dir").mkdir()
    for name in [b"a",b"clean",raw,b"z"]:
        Path(os.fsdecode(name)).write_bytes(name)
    run(git,"add","-A")
    run(git,"commit","-qm","base")
    Path("untracked").touch()
    report(b"")
    print("PASS empty and clean repositories match Git with untracked files hidden")
    Path("untracked").unlink()
    Path("a").write_bytes(b"staged")
    Path("b").write_bytes(b"added")
    Path("z").unlink()
    run(git,"add","-A")
    Path("a").write_bytes(b"a")
    Path("b").unlink()
    Path(os.fsdecode(raw)).write_bytes(b"modified")
    Path("z").touch()
    mixed = b"MM a\0AD b\0 M "+raw+b"\0D  z\0"
    report(mixed)
    run(git,"update-ref","--no-deref","HEAD","HEAD")
    report(mixed)
    print("PASS attached and detached HEAD match Git for MM, AD, M and D together")
    oid = run(git,"rev-parse","HEAD:z").strip().decode()
    (Path(".git/objects")/oid[:2]/oid[2:]).unlink()
    run(sys.executable,resolver,*flags,status=2)
    print("PASS late object failure produced no partial output")
    row = packet(b" M",b"a")
    for malformed in [row+row,row+packet(b"  ",b"A"),packet(b"DD",b"a"),
                      packet(b"  ",b".."),row[:-1],b"".join(packet(b"  ",b"%03d"%i) for i in range(257))]:
        run(candidate,data=malformed,status=2)
    paths = [b"/".join([b"%03d"%i+b"a"*252]+[b"b"*255]*14+[b"c"*254]) for i in range(256)]
    full = b"".join(packet(b"AM",p) for p in paths)
    result = run(candidate,data=full)
    assert result == b"".join(b"AM "+p+b"\0" for p in paths)
    assert len(result) == 1049088
    print("PASS 256 maximum paths emit 1049088 bytes and 6 invalid lists fail")
