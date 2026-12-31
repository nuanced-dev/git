"""Compare HEAD file reads in an isolated Git repository, including broken targets."""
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


def check(path, expected):
    request = b"HEAD:"+path
    assert run(candidate,data=request) == path
    assert show(request) == run(git,*args(request)) == expected


source = Path("src/lib.rt").read_bytes()
tracked = b"experiments/blob/headfile/src/lib.rt"
with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    run(git,"init","-q","--object-format=sha1","--ref-format=files","-b","main")
    run(git,*args(b"HEAD:file"),status=128)
    show(b"HEAD:file",2)
    print("PASS unborn HEAD returns no bytes")
    fixtures = {tracked:source, b"empty":b"", b"raw:\xff":bytes(range(256)),
                b"d/"*15+b"end":b"deep\0", b"file":b"first\n", b"limit":b"x"*9999}
    for path, content in fixtures.items():
        file = Path(os.fsdecode(path))
        file.parent.mkdir(parents=True,exist_ok=True)
        file.write_bytes(content)
    run(git,"add","--all")
    run(git,"commit","-q","-m","fixture")
    first = run(git,"rev-parse","HEAD").strip()
    for path, content in fixtures.items():
        check(path,content)
    print("  HEAD:experiments/blob/headfile/src/lib.rt  %d bytes" % len(source))
    print("  HEAD:limit                                 9999 bytes")
    print("PASS six files including parser source, binary colon name and depth 16")
    Path("file").write_bytes(b"second\n")
    run(git,"add","file")
    Path("file").write_bytes(b"unsaved")
    check(b"file",b"first\n")
    run(git,"commit","-q","-m","advance")
    check(b"file",b"second\n")
    run(git,"update-ref","--no-deref","HEAD",first)
    check(b"file",b"first\n")
    print("PASS staged and worktree changes ignored, branch advance and detachment followed")
    for spec in (b"HEAD:missing", b"HEAD:file/child"):
        run(git,*args(spec),status=128)
        show(spec,2)
    show(b"HEAD:experiments",2)
    for request in (b"",b"HEAD",b"head:file",b"HEAD.file",b"main:file",b"HEAD:",b"HEAD:/file",
                    b"HEAD:./file",b"HEAD:../file",b"HEAD:d//end",b"HEAD:file/",b"HEAD:"+b"x"*256,
                    b"HEAD:"+b"d/"*16+b"end"):
        run(candidate,data=request,status=2)
        show(request,2)
    for i in range(5):
        raw = bytearray(b"HEAD:file")
        raw[i] = 0
        run(candidate,data=raw,status=2)
    run(sys.executable,resolver,*args(b"HEAD:file")[:-1],status=2)
    print("PASS missing paths, directory, 13 excluded requests, five NULs and missing --")
    oid = run(git,"rev-parse","HEAD:file").strip().decode()
    target = Path(".git/objects") / oid[:2] / oid[2:]
    target.unlink()
    target.write_bytes(b"invalid")
    show(b"HEAD:file",2)
    print("PASS corrupt committed blob rejected despite worktree file")
