"""Compare HEAD resolution in an isolated Git repository, including broken targets."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

git = "/git/git"
resolver = Path("head.py").resolve()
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


def resolve(status=0):
    return run(sys.executable, resolver, ".git", status=status)


def check(label, oid, branch=None):
    line = head.read_bytes()
    if branch is None:
        run(git,"symbolic-ref","-q","HEAD",status=1)
        assert line == oid+b"\n"
        assert run(candidate,data=line) == b"\0"+oid
    else:
        ref = run(git,"symbolic-ref","HEAD")
        assert ref == b"refs/heads/"+branch+b"\n"
        assert line == b"ref: "+ref
        assert run(candidate,data=line) == b"\1"+branch
    assert resolve() == run(git,"rev-parse","--verify","HEAD") == oid+b"\n"
    print("  %-12s %s" % (label,oid.decode()))


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    run(git,"init","-q","--object-format=sha1","--ref-format=files","-b","main")
    head = Path(".git/HEAD")
    assert run(candidate,data=head.read_bytes()) == b"\1main"
    run(git,"rev-parse","--verify","HEAD",status=128)
    resolve(2)
    print("PASS unborn branch decodes but has no commit")
    tree = run(git,"mktree").strip()
    first = run(git,"commit-tree",tree,data=b"one").strip()
    next_id = run(git,"commit-tree",tree,"-p",first,data=b"two").strip()
    run(git,"update-ref","refs/heads/main",first)
    check("main",first,b"main")
    run(git,"update-ref","refs/heads/main",next_id)
    check("advanced",next_id,b"main")
    for name in (b"a",b"z"*24,b"z"*63):
        ref = b"refs/heads/"+name
        run(git,"update-ref",ref,first)
        run(git,"symbolic-ref","HEAD",ref)
        check("name-%d"%len(name),first,name)
    run(git,"update-ref","--no-deref","HEAD",next_id)
    check("detached",next_id)
    print("PASS six Git states including two distinct 41-byte formats")
    run(git,"update-ref","refs/heads/topic/a",first)
    run(git,"symbolic-ref","HEAD","refs/heads/topic/a")
    assert run(git,"rev-parse","HEAD") == first+b"\n"
    resolve(2)
    prefix = b"ref: refs/heads/"
    line = prefix+b"main\n"
    bad = (b"",prefix,prefix+b"\n",line[:-1],line+b"\n",line[:-1]+b"\r\n",
           prefix+b"z"*64+b"\n",prefix+b"../a\n",prefix+b"main\0\n",
           b"ref: refs/tags/main\n",b"ref: HEAD\n",first,first.upper()+b"\n")
    for raw in bad:
        head.write_bytes(raw)
        run(candidate,data=raw,status=2)
        resolve(2)
    print("PASS excluded Git branch and 13 malformed or unsupported lines")
    for i in range(len(line)):
        raw = line[:i]+b"\0"+line[i+1:]
        run(candidate,data=raw,status=2)
        run(candidate,data=line[:i],status=2)
    print("PASS 21 NUL substitutions and 21 truncations")
    for target in (tree,b"0"*40):
        head.write_bytes(target+b"\n")
        resolve(2)
    head.write_bytes(line)
    Path(".git/refs/heads/main").write_bytes(prefix+b"a\n")
    resolve(2)
    head.unlink()
    resolve(2)
    head.symlink_to("refs/heads/a")
    resolve(2)
    head.unlink()
    os.mkfifo(head)
    resolve(2)
    print("PASS wrong or missing targets, chain, missing HEAD, symlink and FIFO")
