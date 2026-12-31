"""Compare complete first-parent walks in an isolated Git repository, including broken targets."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

git = "/git/git"
resolver = Path("history.py").resolve()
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


os.environ.update(GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL="/dev/null",GIT_EXEC_PATH="/git")
flags = ["rev-list","--first-parent","HEAD"]


def commit(msg,*parents):
    args = [a for oid in parents for a in ("-p",oid)]
    return run(git,"commit-tree",tree,*args,"-m",msg).strip()


def check(chain, detached=False):
    if detached:
        run(git,"update-ref","--no-deref","HEAD",chain[0])
    else:
        run(git,"update-ref","refs/heads/main",chain[0])
    actual = run(sys.executable,resolver,*flags)
    assert actual == run(git,*flags) == b"".join(i+b"\n" for i in chain)


def row(oid):
    body = run(git,"cat-file","commit",oid)
    return oid+len(body).to_bytes(2,"big")+body


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    run(git,"init","-q","--template=","--object-format=sha1","-b","main")
    run(sys.executable,resolver,*flags,status=128)
    tree = run(git,"mktree").strip()
    root = commit("root")
    left,right = commit("left",root),commit("right",root)
    merge = commit("merge",left,right)
    reverse = commit("reverse",right,left)
    check([root])
    check([left,root])
    check([merge,left,root])
    check([reverse,right,root])
    print("PASS root, linear and both merge orders match Git")
    a,b,c,d = map(row,[merge,left,right,root])
    assert run(candidate,data=merge+a+b+d) == b"".join(i+b"\n" for i in [merge,left,root])
    for data in [merge,merge+a+b,merge+a+c+d,merge+a+d,left+a+b+d,
                 merge+a+b+d+d,merge+a+b+d[:-1],merge+a+b+d+b"x",
                 merge+a+b+d[:42]+b"X"+d[43:],b"Z"*80+d[40:]]:
        run(candidate,data=data,status=2)
    print("PASS 10 invalid walks rejected with no partial output")
    chain = [merge,left,root]
    while len(chain)<32:
        chain.insert(0,commit(str(len(chain)),chain[0]))
    check(chain,True)
    extra = commit("extra",chain[0])
    run(git,"update-ref","--no-deref","HEAD",extra)
    assert len(run(git,*flags).splitlines()) == 33
    run(sys.executable,resolver,*flags,status=128)
    print("PASS detached 32-commit walk matches Git, 33 exceeds the profile")
    run(git,"update-ref","--no-deref","HEAD",merge)
    obj = Path(".git/objects")/left[:2].decode()/left[2:].decode()
    saved = obj.read_bytes()
    obj.unlink()
    run(sys.executable,resolver,*flags,status=128)
    obj.write_bytes(b"damaged")
    run(sys.executable,resolver,*flags,status=128)
    obj.write_bytes(saved)
    raw = run(git,"cat-file","commit",root)
    for body in [b"broken",raw.replace(b"\n\n",b"\nencoding UTF-8\n\n"),
                 raw.replace(b"\nauthor",b"\nparent "+tree+b"\nauthor")]:
        oid = run(git,"hash-object","--literally","-w","-t","commit","--stdin",data=body).strip()
        Path(".git/HEAD").write_bytes(oid+b"\n")
        run(sys.executable,resolver,*flags,status=128)
    print("PASS missing, corrupt and wrong-type parents, malformed and excluded headers refused")
