"""Compare fixed-identity commit-tree with a separate compiled Git repository."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

for k in list(os.environ):
    if k.startswith("GIT_"):
        del os.environ[k]
os.environ.update(GIT_EXEC_PATH="/git",GIT_CONFIG_GLOBAL="/dev/null",GIT_CONFIG_NOSYSTEM="1")
for role in ("AUTHOR","COMMITTER"):
    for key,value in (("NAME","Test"),("EMAIL","test@example.org"),("DATE","1117148400 +0000")):
        os.environ[f"GIT_{role}_{key}"] = value
driver = Path("create.py").resolve()


def call(root,*args,data=b"",status=0):
    p = subprocess.run(args,cwd=root,input=data,capture_output=True,timeout=30)
    assert p.returncode == status, (args[:3],p.returncode,p.stderr[:200])
    if status:
        assert not p.stdout
    return p.stdout


def git(root,*args,data=b""):
    return call(root,"/git/git",*args,data=data)


def compare(label,parents,message):
    args = ["commit-tree",tree]
    for p in parents:
        args.extend(["-p",p])
    args.extend(["-m",message])
    result = call(repo,sys.executable,driver,*args)
    assert result == git(oracle,*args)
    oid = result.strip()
    body = git(repo,"cat-file","commit",oid)
    assert body == git(oracle,"cat-file","commit",oid)
    assert git(repo,"show","-s","--format=%P",oid).split() == parents
    text = body.split(b"\n\n",1)[1]
    assert text == (message+b"\n" if message and not message.endswith(b"\n") else message)
    print(f"{label:12} {len(parents)} parents {len(body):4} bytes  commit {oid[:12].decode()}")
    return oid


with tempfile.TemporaryDirectory() as tmp:
    repo,oracle = Path(tmp)/"candidate",Path(tmp)/"oracle"
    for root in (repo,oracle):
        root.mkdir()
        git(root,"init","-q","--object-format=sha1")
        blob = git(root,"hash-object","-w","--stdin",data=b"file").strip()
        tree = git(root,"mktree",data=b"100644 blob "+blob+b"\tfile\n").strip()
    head = (repo/".git/HEAD").read_bytes()
    base = compare("empty",[],b"")
    a = compare("append LF",[base],b"left")
    assert a == compare("keep LF",[base],b"left\n")
    b = compare("keep LFs",[base],b"right\n\n")
    merge = compare("merge",[a,b],b"merge")
    assert merge != compare("reversed",[b,a],b"merge")
    compare("CR",[],b"one\r")
    compare("LF",[],b"\n")
    compare("UTF-8",[],"café\nline two".encode())
    compare("limit",[],b"x"*9852)
    print("PASS 10 Git IDs, stored bodies and ordered parent lists")
    for args in ([blob,"-m","x"],[tree,"-p",blob,"-m","x"],[tree,"-p",tree,"-m","x"],
                 [tree,"-p",a,"-p",a,"-m","x"],[tree,"-p",a,"-p",b,"-p",base,"-m","x"],
                 [tree,"-m",b"x"*9853],[tree,"-m",b"\xff"],[tree.upper(),"-m","x"],
                 [tree,"-m","x","-m","y"],[tree,"-p",b"1"*40,"-m","x"]):
        call(repo,sys.executable,driver,"commit-tree",*args,status=2)
    print("PASS 10 unsupported forms, bad targets and size violations refused")
    assert (repo/".git/HEAD").read_bytes() == head and not git(repo,"for-each-ref")
    git(repo,"fsck","--strict","--no-dangling",merge)
    print("PASS strict Git fsck and unchanged HEAD with no refs created")
