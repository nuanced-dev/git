"""Compare direct references in an isolated Git repository, including broken targets."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

git = "/git/git"
resolver = Path("branch.py").resolve()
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


def branch(name, status=0):
    return run(sys.executable, resolver, ".git", name, status=status)


def codec(op, data, status=0):
    return run(candidate, data=bytes([op])+data, status=status)


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    run(git, "init", "-q", "--object-format=sha1", "--ref-format=files")
    heads = Path(".git/refs/heads")
    tree = run(git, "mktree").strip()
    first = run(git, "commit-tree", tree, data=b"first\n").strip()
    second = run(git, "commit-tree", tree, "-p", first, data=b"next\n").strip()
    for name in (b"a", b"main", b"release-12", b"z"*63):
        ref = b"refs/heads/"+name
        for tip in (first,second):
            run(git, "update-ref", ref, tip)
            line = (heads / name.decode()).read_bytes()
            assert codec(0,tip) == line == tip+b"\n"
            assert codec(1,line) == tip
            assert codec(2,name) == name
            assert branch(name) == run(git,"rev-parse","--verify",ref) == line
            assert run(git,"show-ref","--verify","--hash",ref) == line
            if name == b"main":
                print("  refs/heads/main  " + tip.decode())
    print("PASS eight Git branch reads and exact loose lines before and after updates")
    branch(b"missing",2)
    for name in (b"", b"../main", b"/main", b".", b"..", b"-a", b"0", b"a"*64, b"a.lock"):
        branch(name,2)
    for name in (b"Topic", b"user/topic", b"v1.0", b"x_y"):
        ref = b"refs/heads/"+name
        run(git,"update-ref",ref,first)
        assert run(git,"rev-parse","--verify",ref) == first+b"\n"
        branch(name,2)
    print("PASS missing branch, nine invalid requests and four excluded Git names")
    probe = heads / "probe"
    for raw in (b"",first,first+b"\r\n",first+b"\n\n",first.upper()+b"\n",
                first+b"\0",b"ref: refs/heads/main\n",first[1:]+b"\n"):
        probe.write_bytes(raw)
        codec(1,raw,2)
        branch(b"probe",2)
    for bad in (b"0"*40,tree,run(git,"hash-object","-w","--stdin",data=b"data").strip()):
        probe.write_bytes(bad+b"\n")
        branch(b"probe",2)
    print("PASS eight malformed or unsupported lines and three invalid targets")
    probe.unlink()
    probe.symlink_to("main")
    branch(b"probe",2)
    probe.unlink()
    os.mkfifo(probe)
    branch(b"probe",2)
    heads.rename(heads.with_name("moved"))
    heads.symlink_to("moved")
    branch(b"main",2)
    print("PASS symlink leaf, FIFO and symlink directory rejected")
    for x in (b"",first.upper(),b"g"*40,first[:-1],first+b"\n"):
        codec(0,x,2)
    for x in (b"0"*40,b"f"*40):
        assert codec(1,codec(0,x)) == x
    for i in range(256):
        b = bytes([i])
        for prefix, allowed in ((b"",b"abcdefghijklmnopqrstuvwxyz"),
                                (b"a",b"abcdefghijklmnopqrstuvwxyz0123456789-")):
            assert codec(2,prefix+b,0 if b in allowed else 2) == (prefix+b if b in allowed else b"")
        assert codec(1,first+b,0 if i == 10 else 2) == (first if i == 10 else b"")
    print("PASS 768 byte probes across name start, suffix and line ending")
