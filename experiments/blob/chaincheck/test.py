"""Compare ancestor lookups in an isolated Git repository, including broken targets."""
import os
import zlib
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
flags = ["rev-parse","--verify"]


def commit(msg,*parents):
    args = [a for oid in parents for a in ("-p",oid)]
    return run(git,"commit-tree",tree,*args,"-m",msg).strip()


def lookup(n, status=0):
    return run(sys.executable,resolver,*flags,"HEAD~"+str(n),status=status)


def check(chain, distances, detached=False):
    if detached:
        run(git,"update-ref","--no-deref","HEAD",chain[0])
    else:
        run(git,"update-ref","refs/heads/main",chain[0])
    for n in distances:
        assert lookup(n) == run(git,*flags,"HEAD~"+str(n)) == chain[n]+b"\n"


def pair(oid):
    body = run(git,"cat-file","commit",oid)
    return oid+len(body).to_bytes(2,"big")+body


def witness(oid):
    path = oid[:2]+b"/"+oid[2:]
    frame = zlib.decompress((Path(".git/objects")/path.decode()).read_bytes())
    return path+oid+len(frame).to_bytes(2,"big")+frame


def row(oid):
    return pair(oid)+witness(oid)


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    run(git,"init","-q","--template=","--object-format=sha1","-b","main")
    lookup(0,128)
    tree = run(git,"mktree").strip()
    root = commit("root")
    left,right = commit("left",root),commit("right",root)
    merge = commit("merge",left,right)
    reverse = commit("reverse",right,left)
    check([root],[0])
    check([left,root],[0,1])
    check([merge,left,root],[0,1,2])
    check([reverse,right,root],[0,1,2])
    lookup(3,128)
    run(git,*flags,"HEAD~3",status=128)
    print("PASS 9 lookups match Git on root, linear and both merge orders, past root refused")
    a,b,c,d = map(row,[merge,left,right,root])
    assert run(candidate,data=b"\1"+merge+a+b) == left+b"\n"
    for data in [merge,merge+a,merge+a+c,merge+a+d,left+a+b,
                 merge+a+b+d,merge+a+b[:-1],merge+a+b+b"x",
                 merge+a+b[:42]+b"X"+b[43:],b"Z"*80+d[40:]+b]:
        run(candidate,data=b"\1"+data,status=2)
    print("PASS 10 invalid prefixes refused without output")
    legacy = candidate.parent.parent/"ancestor"/"candidate"
    header = b"\2"+merge
    # Change only the middle message, then redirect the middle parent.
    for edited,target in [(pair(left).replace(b"left\n",b"fake\n"),root),
                          (pair(left).replace(root,right),right)]:
        assert edited != pair(left)
        assert run(legacy,data=header+pair(merge)+edited+pair(target)) == target+b"\n"
        run(candidate,data=header+a+edited+witness(left)+row(target),status=2)
    print("PASS changed message and redirected first parent refused")
    for fake in [witness(right),witness(left)[:41]+right+witness(left)[81:],
                 witness(left)[:-1],witness(left)[83:],b""]:
        run(candidate,data=header+a+pair(left)+fake+d,status=2)
    print("PASS five substituted or incomplete middle frames refused")
    chain = [merge,left,root]
    while len(chain)<36:
        chain.insert(0,commit(str(len(chain)),chain[0]))
    check(chain,[0,1,10,31],True)
    assert run(git,*flags,"HEAD~32") == chain[32]+b"\n"
    for n in ["","00","01","+1","-1","1x",32,255]:
        lookup(n,128)
    print("PASS 4 detached lookups through distance 31 in 36 commits, 8 selectors excluded")
    run(git,"update-ref","--no-deref","HEAD",merge)
    obj = Path(".git/objects")/left[:2].decode()/left[2:].decode()
    saved = obj.read_bytes()
    obj.unlink()
    assert lookup(0) == merge+b"\n"
    lookup(1,128)
    obj.write_bytes(b"damaged")
    lookup(1,128)
    obj.write_bytes(saved)
    raw = run(git,"cat-file","commit",root)
    for n,body in enumerate([b"broken",raw.replace(b"\n\n",b"\nencoding UTF-8\n\n"),
                             raw.replace(b"\nauthor",b"\nparent "+tree+b"\nauthor")]):
        oid = run(git,"hash-object","--literally","-w","-t","commit","--stdin",data=body).strip()
        Path(".git/HEAD").write_bytes(oid+b"\n")
        lookup(int(n==2),128)
    print("PASS missing, corrupt and wrong-type targets refused, shorter prefix still works")
