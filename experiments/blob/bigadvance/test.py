import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import hashlib

here = Path(__file__).resolve().parent
for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]
os.environ.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null",
                  GIT_INDEX_VERSION="2", GIT_EXEC_PATH="/git")
for role in ("AUTHOR","COMMITTER"):
    for key,value in (("NAME","Test"),("EMAIL","test@example.org"),("DATE","1117148400 +0000")):
        os.environ[f"GIT_{role}_{key}"] = value
isolated = dict(os.environ, PATH="/nonexistent")
del isolated["GIT_EXEC_PATH"]


def git(*args,data=b""):
    return subprocess.run(["/git/git",*args],cwd=repo,input=data,
                          capture_output=True,check=True).stdout


def commit(root,*parents):
    args = [x for parent in parents for x in ("-p",parent)]
    return git("commit-tree",root,*args,data=b"snapshot\n").strip()


import cli


def run(tool,*args,status=0):
    r = subprocess.run([sys.executable,"-B",here.parent/tool/"cli.py",*args],
                       cwd=repo,env=isolated,capture_output=True,timeout=900)
    assert r.returncode==status,r.stderr
    if status:
        assert not r.stdout
    return r.stdout


import zlib


def init(path):
    path.mkdir()
    subprocess.run(["/git/git","init","-q","--template=","--object-format=sha1","-b","main"],
                   cwd=path,check=True)


with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    repo = base/"source"
    init(repo)
    subprocess.run(["/git/git","unpack-objects","-q"],cwd=repo,stdin=sys.stdin.buffer,check=True)
    root = "d7e2f97d5415c4f43fcaa9e022a4cbfb16b4e983"
    git("config","core.logAllRefUpdates","false")
    git("update-ref","refs/heads/main",commit(root))
    run("bigindex","read-tree","HEAD")
    index = repo/".git/index"
    before = index.read_bytes()
    name = "blob/bigadd/src/lib.rt"
    work = repo/name
    work.parent.mkdir(parents=True)
    work.write_bytes((here.parent/"bigadd/src/lib.rt").read_bytes())
    run("biginsert","--literal-pathspecs","add","--",name)
    after = index.read_bytes()
    print("SOURCE",len(before),"index bytes before insertion and",len(after),"after")
    parent = git("rev-parse","HEAD").strip()
    msg = "Stage the index writer"
    head = repo/".git/HEAD"
    attached = head.read_bytes()
    git("update-ref","refs/heads/other",parent)
    run("bigadvance","other",parent,"-m",msg,status=2)
    run("bigadvance","main",root,"-m",msg,status=2)
    head.write_bytes(parent+b"\n")
    run("bigadvance","main",parent,"-m",msg,status=2)
    head.write_bytes(attached)
    refs = git("show-ref")
    target = "d03f27217530b3b5cc6cc5c51ce13a7cf3ed8b0d"
    lock = repo/".git/refs/heads/main.lock"
    lock.write_bytes(b"owner")
    run("bigadvance","main",parent,"-m",msg,status=2)
    assert lock.read_bytes()==b"owner" and git("show-ref")==refs
    lock.unlink()
    print("PASS branch lock preserved, wrong branch, stale parent and detached HEAD refused")
    oracle = base/"oracle"
    shutil.copytree(repo,oracle)
    output = run("bigadvance","main",parent,"-m",msg)
    child = output.strip()
    assert git("rev-parse",child+b"^").strip()==parent
    assert git("rev-parse",child+b"^{tree}").strip().decode()==target
    body = git("cat-file","commit",child)
    assert body.startswith(b"tree "+target.encode()+b"\nparent "+parent+b"\n")
    assert git("ls-tree","-rz",child).count(b"\0")==2350
    def changes():
        return git("diff-tree","--no-renames","--name-status","-r","-z",parent,child)
    diff = changes()
    assert diff==b"A\0"+name.encode()+b"\0"
    git("fsck","--strict","--no-dangling",child)
    assert index.read_bytes()==after and head.read_bytes()==attached and not lock.exists()
    assert git("rev-parse","HEAD")==output and git("rev-parse","other").strip()==parent
    assert git("cat-file","blob","HEAD:"+name)==work.read_bytes()
    final = git("show-ref")
    run("bigadvance","main",parent,"-m",msg,status=2)
    assert git("show-ref")==final
    def reject(stored,tree):
        flags = bytes([len(attached),4,2])+len(body).to_bytes(2,"big")
        packet = flags+parent+parent+b"\n"+output+tree+b"\n"+attached+b"main"+body+stored
        r = subprocess.run([here/"candidate"],input=packet,capture_output=True)
        assert r.returncode==2 and not r.stdout
    reject(body[:-2]+b"X\n",target.encode())
    reject(body,root.encode())
    print("PASS altered message, wrong staged tree and replay of old parent refused")
    assert work.read_bytes()==(here.parent/"bigadd/src/lib.rt").read_bytes()
    print("PASS strict fsck and HEAD source readback, unchanged index and working source")
    repo = oracle
    tree = git("write-tree").strip()
    assert tree.decode()==target
    assert git("commit-tree",tree,"-p",parent,"-m",msg)==output
    assert git("cat-file","commit",child)==body and changes()==diff
    git("update-ref","refs/heads/main",child,parent)
    assert git("show-ref")==final and git("rev-parse","HEAD")==output
    assert git("cat-file","blob","HEAD:"+name)==work.read_bytes()
    print("PASS Git update-ref matches both branches")
    print("TREE",tree.decode(),"2350 paths")
    print("PARENT",parent.decode())
    print("CHILD",child.decode())
    print("MATCH",len(body),"commit bytes and one addition",name)
