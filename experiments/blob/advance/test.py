"""Publish two generations of the actual package against independent Git."""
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
         "main.rs","BUILD.bazel","check.sh","publish.py","test.py"]
sources = {"advance/"+f:(here/f).read_bytes() for f in files}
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
    output = candidate("advance/publish.py","main",parent,label)
    tree = git(oracle,"write-tree").strip()
    args = ["-p",parent] if parent else []
    assert output == git(oracle,"commit-tree",tree,*args,"-m",label)
    oid = output.strip()
    git(oracle,"update-ref","refs/heads/main",oid,parent or b"0"*40)
    for root in (repo,oracle):
        assert git(root,"rev-parse","HEAD") == output
        assert (root/".git/HEAD").read_bytes() == b"ref: refs/heads/main\n"
    assert git(repo,"ls-files","--stage","-z") == git(oracle,"ls-files","--stage","-z")
    objects = graph(repo,b"HEAD")
    assert objects == graph(oracle,b"HEAD")
    for path,body in expected.items():
        req = "HEAD:"+path
        assert candidate("headfile/cli.py","--git-dir",".git","show",req,"--") == body
        assert git(oracle,"show",req,"--") == body
    print(f"{label:6}  {len(expected)} files  {len(objects):2} objects  HEAD {oid[:12].decode()}")
    return oid,tree


def refused(name,parent,oid,tree):
    before = branch.read_bytes()
    try:
        publish.publish(gitdir,name,parent,oid,tree)
    except (ValueError,subprocess.CalledProcessError):
        pass
    else:
        raise AssertionError("unexpected publication")
    assert branch.read_bytes() == before


from unittest.mock import patch
import publish

with tempfile.TemporaryDirectory() as tmp:
    repo,oracle = Path(tmp)/"candidate",Path(tmp)/"oracle"
    for root in (repo,oracle):
        root.mkdir()
        git(root,"init","-q","-b","main","--object-format=sha1")
        git(root,"config","core.logAllRefUpdates","false")
    gitdir = repo/".git"
    branch = gitdir/"refs/heads/main"
    first = dict(list(sources.items())[:4])
    stage(first)
    root,t0 = check(b"","root",first)
    stage(dict(list(sources.items())[4:]))
    for r in (repo,oracle):
        (r/"advance/src/lib.rt").write_bytes(b"unstaged\n")
    child,t1 = check(root,"child",sources)
    assert t1 != t0
    print("PASS both attached histories match Git byte for byte")
    print("PASS 13 HEAD:path reads including the staged kernel after a worktree edit")
    git(repo,"fsck","--strict","--no-dangling")
    print("PASS strict fsck with HEAD as the default tip")

    def next_commit(msg):
        return candidate("makecommit/create.py","commit-tree",t1,"-p",child,"-m",msg).strip()

    proposed = next_commit("proposal")
    rival = next_commit("rival")
    refused(b"main",root,child,t1)
    refused(b"main",child,root,t0)
    refused(b"main",child,proposed,t0)
    refused(b"other",b"",root,t0)
    assert not (gitdir/"refs/heads/other").exists()
    head = gitdir/"HEAD"
    attached = head.read_bytes()
    head.write_bytes(child+b"\n")
    refused(b"main",child,proposed,t1)
    head.write_bytes(attached)
    print("PASS stale tip, wrong parent, wrong tree, other branch and detached HEAD refused")

    original = publish.update
    def intervene(directory,name,new,old):
        git(repo,"update-ref","refs/heads/main",rival,child)
        return original(directory,name,new,old)

    with patch.object(publish,"update",intervene):
        try:
            publish.publish(gitdir,b"main",child,proposed,t1)
        except ValueError:
            pass
        else:
            raise AssertionError("lost intervening Git update")
    assert git(repo,"rev-parse","HEAD").strip() == rival
    assert not branch.with_suffix(".lock").exists() and head.read_bytes() == attached
    print("PASS competing Git update survived the final locked comparison")
