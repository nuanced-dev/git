"""Compare historical file reads in an isolated Git repository, including broken targets."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

git = "/git/git"
resolver = Path("cli.py").resolve()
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


def args(request):
    return ("--git-dir", ".git", "show", request, "--")


def show(request, status=0):
    return run(sys.executable, resolver, *args(request), status=status)


os.environ.update(GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL="/dev/null",GIT_EXEC_PATH="/git")


def check(n,path,expected):
    request = b"HEAD~"+str(n).encode()+b":"+path
    assert show(request) == run(git,*args(request)) == expected


def commit(text, *parents):
    Path("file").write_bytes(text)
    run(git,"add","--all")
    tree = run(git,"write-tree").strip()
    edges = [arg for parent in parents for arg in ("-p",parent)]
    return run(git,"commit-tree",tree,*edges,"-m","fixture").strip()


source = Path("src/lib.rt").read_bytes()
with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    run(git,"init","-q","--template=","--object-format=sha1","-b","main")
    show(b"HEAD~0:file",128)
    Path("gone").write_bytes(b"")
    raw = b"d/:a:\xff"
    Path("d").mkdir()
    Path(os.fsdecode(raw)).write_bytes(bytes(range(256)))
    Path("d/lib.rt").write_bytes(source)
    root = commit(b"root")
    Path("gone").unlink()
    left = commit(b"left",root)
    right = commit(b"right",root)
    merge = commit(b"merge",left,right)
    reverse = commit(b"reverse",right,left)
    run(git,"update-ref","refs/heads/main",merge)
    Path("file").write_bytes(b"worktree")
    check(0,b"file",b"merge")
    check(1,b"file",b"left")
    check(2,b"file",b"root")
    check(2,b"gone",b"")
    check(1,raw,bytes(range(256)))
    check(2,b"d/lib.rt",source)
    run(git,"update-ref","--no-deref","HEAD",reverse)
    check(1,b"file",b"right")
    print("PASS 7 Git reads including reversed merges, deleted file, raw colons and parser source")
    for request in (b"HEAD~0:gone",b"HEAD~3:file",b"HEAD~1:missing"):
        show(request,128)
        run(git,*args(request),status=128)
    print("PASS 3 missing paths or ancestors match exit 128 and empty stdout")
    for n in range(32):
        req = b"HEAD~"+str(n).encode()+b":"+raw
        assert run(candidate,data=req) == bytes([n])+raw
    for req in (b"",b"HEAD:file",b"head~1:file",b"HEAD~01:file",b"HEAD~32:file",
                b"HEAD~100:file",b"HEAD~-1:file",b"HEAD~:file",b"HEAD~1.",b"HEAD~10.",
                b"HEAD~0:",b"HEAD~0:/file",b"HEAD~0:a//b",b"HEAD~1:..",b"HEAD~2:a\0b",
                b"HEAD~1:"+b"x"*256,b"HEAD~1:"+b"d/"*16+b"end"):
        run(candidate,data=req,status=2)
    print("PASS 32 distances preserve raw paths, 17 malformed or excluded requests refused")
    oid = run(git,"rev-parse","HEAD~1:file").strip().decode()
    target = Path(".git/objects") / oid[:2] / oid[2:]
    target.write_bytes(b"invalid")
    show(b"HEAD~1:file",128)
    print("PASS corrupt ancestor blob refused despite a readable worktree file")
