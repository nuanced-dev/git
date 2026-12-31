import os
from pathlib import Path
import subprocess
import sys
import tempfile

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




def run(root,path,status=0):
    r = subprocess.run([sys.executable,"-B",here/"cli.py","show",path],
                       cwd=root,env=isolated,capture_output=True,timeout=240)
    assert r.returncode==status,r.stderr
    if status:
        assert not r.stdout
    return r.stdout


with tempfile.TemporaryDirectory() as tmp:
    repo = Path(tmp)/"repo"
    repo.mkdir()
    git("init","-q","--template=","--object-format=sha1","-b","main")
    subprocess.run(["/git/git","unpack-objects","-q"],cwd=repo,
                   stdin=sys.stdin.buffer,check=True)
    old = "a63b22ed16404665f01c5fb49c7b5c1249312f4c"
    new = "d7e2f97d5415c4f43fcaa9e022a4cbfb16b4e983"
    empty = git("mktree").strip().decode()
    tip = commit(new,commit(old,commit(empty)))
    git("update-ref","refs/heads/main",tip)
    primary = (repo/".git/HEAD").read_bytes()
    attached = Path(tmp)/"review"
    detached = Path(tmp)/"prior"
    git("worktree","add","--no-checkout","-b","verified-git",attached,"HEAD")
    git("worktree","add","--no-checkout","--detach",detached,"HEAD~1")
    print("SOURCE two Git worktrees at adjacent public experiments snapshots")

    from cli import packet

    def compare(root,rev,status=0):
        expected = subprocess.run(["/git/git","show",rev],cwd=root,capture_output=True)
        assert expected.returncode==status,expected.stderr
        output = run(root,rev,status)
        assert output==expected.stdout
        print("MATCH",root.name,rev,"exit",status,len(output),"bytes")
        return output

    site = "site/build.mjs"
    added = "blob/recursivetree/main.rs"
    now = compare(attached,"HEAD~0:"+site)
    prior = compare(attached,"HEAD~1:"+site)
    assert prior!=now and prior==compare(detached,"HEAD~0:"+site)
    assert compare(attached,"HEAD~0:"+added)
    compare(attached,"HEAD~1:"+added,128)
    compare(detached,"HEAD~1:"+site,128)
    compare(attached,"HEAD~3:"+site,128)
    git("-C",attached,"read-tree","HEAD")
    file = attached/site
    file.parent.mkdir(parents=True)
    file.write_bytes(now+b"// staged\n")
    git("-C",attached,"add","--",site)
    file.write_bytes(now+b"// working\n")
    index = repo/".git/worktrees/review/index"
    saved = index.read_bytes()
    assert compare(attached,"HEAD~1:"+site)==prior
    parent = git("rev-parse","HEAD~1").strip()
    objects = repo/".git/objects"
    chain = packet(objects,tip+b"\n",1)
    for bad in (tip+b"\n"+chain,parent+b" "+chain,parent+b"\n"+chain[:-1]+b"!"):
        r = subprocess.run([here/"candidate"],input=bad,capture_output=True)
        assert r.returncode==2 and not r.stdout
    print("PASS wrong revision, malformed line and changed commit refused")
    git("update-ref","refs/heads/verified-git",parent,tip)
    assert compare(attached,"HEAD~0:"+site)==prior
    assert git("rev-parse","HEAD").strip()==tip and (repo/".git/HEAD").read_bytes()==primary
    assert index.read_bytes()==saved and file.read_bytes()==now+b"// working\n"
    print("PASS moved branch observed, primary, staged and working edits preserved")
