"""Rehearse two generations of the actual package against independent Git."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

for k in list(os.environ):
    if k.startswith("GIT_"):
        del os.environ[k]
os.environ.update(GIT_EXEC_PATH="/git",GIT_CONFIG_GLOBAL="/dev/null",
                  GIT_CONFIG_NOSYSTEM="1",GIT_INDEX_VERSION="2")
for role in ("AUTHOR","COMMITTER"):
    for key,value in (("NAME","Test"),("EMAIL","test@example.org"),("DATE","1117148400 +0000")):
        os.environ[f"GIT_{role}_{key}"] = value
here = Path.cwd()
files = ["src/lib.rt","specs/Lib.antt","proofs/Lib.antt","proofs/Invariants.antt",
         "main.rs","BUILD.bazel","check.sh","run.py","test.py"]
sources = {"selfsnapshot/"+f:(here/f).read_bytes() for f in files}
isolated = {**os.environ,"PATH":"/nonexistent"}
isolated.pop("GIT_EXEC_PATH")


def git(root,*args):
    return subprocess.run(["/git/git",*args],cwd=root,capture_output=True,check=True).stdout


def candidate(script,*args):
    return subprocess.run([sys.executable,here.parent/script,*args],cwd=repo,
                          capture_output=True,check=True,env=isolated,timeout=120).stdout


def stage(items):
    for name,body in items.items():
        for root in (repo,oracle):
            file = root/name
            file.parent.mkdir(exist_ok=True,parents=True)
            file.write_bytes(body)
            file.chmod(0o644)
        candidate("addfile/add.py","add","--",name)
        git(oracle,"--literal-pathspecs","add","--",name)


def graph(root,oid):
    result = {}
    for row in git(root,"rev-list","--objects",oid).splitlines():
        obj = row.split()[0]
        kind = git(root,"cat-file","-t",obj).strip()
        result[obj] = (kind,git(root,"cat-file",kind,obj))
    return result


def check(parent,label,expected):
    output = candidate("selfsnapshot/run.py",parent,label)
    tree = git(oracle,"write-tree").strip()
    args = ["-p",parent] if parent else []
    assert output == git(oracle,"commit-tree",tree,*args,"-m",label)
    oid = output.strip()
    assert git(repo,"ls-files","--stage","-z") == git(oracle,"ls-files","--stage","-z")
    objects = graph(repo,oid)
    assert objects == graph(oracle,oid)
    for path,body in expected.items():
        assert candidate("showfile/show.py",".git/objects",oid,path) == body
    print(f"{label:6}  {len(expected)} files  {len(objects):2} objects  commit {oid[:12].decode()}")
    return oid,tree,objects[oid][1]


with tempfile.TemporaryDirectory() as tmp:
    repo,oracle = Path(tmp)/"candidate",Path(tmp)/"oracle"
    for root in (repo,oracle):
        root.mkdir()
        git(root,"init","-q","--object-format=sha1")
    head = (repo/".git/HEAD").read_bytes()
    first = dict(list(sources.items())[:4])
    stage(first)
    root,t0,b0 = check(b"","root",first)
    stage(dict(list(sources.items())[4:]))
    path = "selfsnapshot/src/lib.rt"
    for r in (repo,oracle):
        (r/path).write_bytes(b"unstaged\n")
    child,t1,b1 = check(root,"child",sources)
    assert t1 != t0 and candidate("showfile/show.py",".git/objects",root,path) == sources[path]
    print("PASS both reachable graphs match Git byte for byte")
    print("PASS 14 source reads including the original after an unstaged edit")
    merge = b1.replace(b"author ",b"parent "+child+b"\nauthor ",1)
    for kind,t,p,body in [(1,t0,b"",b0),(2,t1,b"",b0),(2,t1,b"",b1),(2,t1,child,b1),
                          (2,t0,root,b0),(2,t1,root,merge),(2,t1,root,b1[:48]),
                          (2,t1,root,b1+b"\0"),(2,t1,root,b1.ljust(10000,b"x"))]:
        packet = bytes([kind,bool(p)])+t+p+body
        result = subprocess.run([here/"candidate"],input=packet,capture_output=True)
        assert result.returncode == 2 and not result.stdout
    print("PASS 9 wrong types, edges or invalid commit bodies refused")
    git(repo,"fsck","--strict","--no-dangling",child)
    assert head == (repo/".git/HEAD").read_bytes() and not git(repo,"for-each-ref")
    print("PASS strict fsck, unchanged HEAD and no refs created")
