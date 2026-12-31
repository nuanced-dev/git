"""Compare HEAD resolution in an isolated Git repository, including broken targets."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

git = "/git/git"
resolver = Path("tip.py").resolve()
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


def check(name, tip, status=0):
    assert run(sys.executable, resolver, ".git", name, tip, status=status) == b""


def attached(name, tip):
    assert run(git, "symbolic-ref", "HEAD") == b"refs/heads/" + name + b"\n"
    assert run(git, "rev-parse", "--verify", "HEAD") == tip + b"\n"
    check(name, tip)


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    run(git, "init", "-q", "-b", "main", "--template=")
    main = Path(".git/refs/heads/main")
    check(b"main", b"0"*40, 2)
    run(git, "commit", "-qm", "initial", "--allow-empty")
    old = run(git, "rev-parse", "HEAD").strip()
    attached(b"main", old)
    run(git, "branch", "review-2")
    run(git, "symbolic-ref", "HEAD", "refs/heads/review-2")
    attached(b"review-2", old)
    check(b"main", old, 2)
    print("PASS main and review-2 share a commit. Expected main refused on review-2")
    run(git, "symbolic-ref", "HEAD", "refs/heads/main")
    run(git, "commit", "-qm", "next", "--allow-empty")
    new = run(git, "rev-parse", "HEAD").strip()
    attached(b"main", new)
    check(b"main", old, 2)
    run(git, "checkout", "-q", "--detach", new)
    run(git, "symbolic-ref", "-q", "HEAD", status=1)
    assert run(git, "rev-parse", "HEAD") == new+b"\n"
    check(b"main", new, 2)
    print("PASS stale ID and detached HEAD refused")
    longest = b"a"*63
    run(git, "checkout", "-qb", longest)
    attached(longest, new)
    print("PASS four attached observations match symbolic-ref and rev-parse")
    run(git, "symbolic-ref", "HEAD", "refs/heads/main")
    for line in [new, new+b"\r\n", new.upper()+b"\n", b"g"*40+b"\n"]:
        main.write_bytes(line)
        check(b"main", line[:40], 2)
    main.unlink()
    check(b"main", new, 2)
    main.symlink_to(longest.decode())
    check(b"main", new, 2)
    print("PASS unborn, malformed, missing and symlink refs refused")
    first = b"ref: refs/heads/"
    for name in [b"", b"A", b"a/b", b"a.", b"../HEAD", b"a"*64, b"a\0"]:
        head = first+name+b"\n"
        run(candidate, data=bytes([len(head)])+head+new+b"\n"+new+name, status=2)
    head = first+b"main\n"
    packet = bytes([len(head)])+head+new+b"\n"+new+b"main"
    run(candidate, data=packet)
    for i in range(len(packet)):
        run(candidate, data=packet[:i], status=2)
    print("PASS seven invalid names and all", len(packet), "strict packet prefixes refused")
