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




def run(root,status=0):
    r = subprocess.run([sys.executable,"-B",here/"cli.py","ls-files","-sz"],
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
    git("read-tree","HEAD")
    primary_index = (repo/".git/index").read_bytes()
    print("SOURCE attached tip and detached parent in two linked worktrees")

    def index(root):
        return repo/".git/worktrees"/root.name/"index"

    def compare(root,count):
        path = index(root)
        before = path.read_bytes() if path.exists() else None
        output = run(root)
        assert output==git("-C",root,"ls-files","-sz")
        assert output.count(b"\0")==count
        assert (path.read_bytes() if path.exists() else None)==before
        print("MATCH",root.name,count,"rows",len(output),"bytes")
        return output

    compare(attached,0)
    for root in (attached,detached):
        git("-C",root,"read-tree","HEAD")
    tip_rows = compare(attached,2349)
    prior_rows = compare(detached,2336)
    prior_index = index(detached).read_bytes()
    target = "blob/trees/src/lib.rt"
    git("-C",attached,"update-index","--force-remove","--",target)
    removed = compare(attached,2348)
    suffix = b"\t"+target.encode()+b"\0"
    assert suffix in tip_rows and suffix not in removed
    assert compare(detached,2336)==prior_rows and suffix in prior_rows
    assert index(detached).read_bytes()==prior_index
    print("PASS staged removal affects review alone")
    admin = index(detached).parent
    for path,bad in [(detached/".git",(attached/".git").read_bytes()),
                     (admin/"gitdir",os.fsencode(attached/".git")+b"\n"),
                     (admin/"commondir",b"../xx\n"),
                     (index(detached),prior_index[:-1]+bytes([prior_index[-1]^1]))]:
        original = path.read_bytes()
        path.write_bytes(bad)
        run(detached,128)
        path.write_bytes(original)
    print("PASS forged links, wrong commondir and bad checksum refused")
    index(detached).rename(admin/"saved")
    index(detached).symlink_to(index(attached))
    run(detached,128)
    assert (repo/".git/HEAD").read_bytes()==primary
    assert (repo/".git/index").read_bytes()==primary_index
    print("PASS symlink refused and primary HEAD and index unchanged")
