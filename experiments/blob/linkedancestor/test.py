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




def run(root,rev,status=0):
    r = subprocess.run([sys.executable,"-B",here/"cli.py","rev-parse","--verify",rev],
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
    parent = git("rev-parse","HEAD~1").strip()
    base = git("rev-parse","HEAD~2").strip()

    def compare(root,n,expected):
        rev = f"HEAD~{n}"
        admin = repo/".git/worktrees"/root.name
        files = (root/".git",admin/"gitdir",admin/"HEAD",admin/"commondir")
        before = [x.read_bytes() for x in files]
        ref = subprocess.run(["/git/git","rev-parse","--verify",rev],cwd=root,capture_output=True)
        assert ref.returncode==(0 if expected else 128)
        data = run(root,rev,ref.returncode)
        assert data==ref.stdout==(expected+b"\n" if expected else b"")
        assert [x.read_bytes() for x in files]==before
        assert git("rev-parse","--verify","HEAD")==tip+b"\n"
        print("MATCH",root.name,rev,data.strip().decode() or "exit 128")

    for n,expected in enumerate([tip,parent,base,None]):
        compare(attached,n,expected)
    for n,expected in enumerate([parent,base,None]):
        compare(detached,n,expected)
    objects = repo/".git/objects"
    chain = packet(objects,tip+b"\n",1)
    wrong = packet(objects,base+b"\n",0)[82:]
    first = packet(objects,tip+b"\n",0)[82:]
    for bad in (chain[:1]+parent+chain[41:], chain[:41]+b" "+chain[42:],
                chain[:82]+first+wrong, b"\0"+chain[1:],chain[:-1]+b"!"):
        out = subprocess.run([here/"candidate"],input=bad,capture_output=True)
        assert out.returncode==2 and not out.stdout
    print("PASS stale tip, missing LF, wrong parent, wrong depth and altered frame refused")
    git("update-ref","refs/heads/verified-git",parent,tip)
    compare(attached,1,base)
    assert (repo/".git/HEAD").read_bytes()==primary
    print("PASS moved branch observed and primary main preserved")
