import os
from pathlib import Path
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]
os.environ.update(GIT_OPTIONAL_LOCKS="0",GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null",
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
    r = subprocess.run([sys.executable,"-B",here/"cli.py","checkout-index","-z","--stdin"],input=path,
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

    import cli
    git("-C",detached,"read-tree","HEAD")
    sibling = index(detached).read_bytes()
    subprocess.run([sys.executable,"-B",here.parent/"linkedread/cli.py","read-tree","HEAD~0"],
                   cwd=attached,env=isolated,check=True,timeout=300)
    before = index(attached).read_bytes()
    names = git("-C",attached,"ls-files","-z","--","blob/trees","site/build.mjs")
    assert names.count(b"\0")==15 and names.endswith(b"site/build.mjs\0")
    print("SOURCE checked index with",git("-C",attached,"ls-files","-z").count(b"\0"),"entries")
    p = b"site/build.mjs"
    row = git("-C",attached,"ls-files","-sz","--",p)
    for request,end,bad in [(p+b"x",b"\0",row),(p,b"!",row),(p,b"\0",row[:-2]+b"x\0")]:
        try:
            cli.prepare(request,end,p,row[7:47],bad,b"test")
        except subprocess.CalledProcessError as e:
            assert e.returncode==2
        else:
            raise AssertionError("invalid request accepted")
    for invalid in (names[:-1],names+names,names+b"absent\0",names+b".git/HEAD\0",names+b"../bad\0"):
        run(attached,invalid,1)
        assert not (attached/"blob").exists()
    print("PASS wrong name, delimiter, stage row and invalid input refused")
    site = attached/"site"
    site.symlink_to(detached,target_is_directory=True)
    run(attached,names,1)
    assert not (attached/"blob").exists() and not (detached/"build.mjs").exists()
    site.unlink()
    site.mkdir()
    file = site/"build.mjs"
    file.write_bytes(b"preserve")
    run(attached,names,1)
    assert file.read_bytes()==b"preserve" and not (attached/"blob").exists()
    file.unlink()
    print("PASS symlink parent and occupied final path refused before writing")
    assert run(attached,names)==b""
    assert index(attached).read_bytes()==before
    assert index(detached).read_bytes()==sibling
    alternate = Path(tmp)/"oracle-index"
    alternate.write_bytes(before)
    def oracle(*args,data=b""):
        subprocess.run(["/git/git",*args],cwd=attached,check=True,input=data,
                       env=dict(os.environ,GIT_INDEX_FILE=str(alternate)))
    oracle("checkout-index","--prefix=oracle/","-z","--stdin",data=names)
    paths = [os.fsdecode(name) for name in names.split(b"\0")[:-1]]
    actual = {name:(attached/name).read_bytes() for name in paths}
    assert actual=={name:(attached/"oracle"/name).read_bytes() for name in paths}
    print("MATCH",len(actual),"files",sum(map(len,actual.values())),"bytes")
    print("ORACLE checkout refreshed index",alternate.read_bytes()!=before)
    alternate.write_bytes(before)
    oracle("diff","--quiet","--","blob/trees","site/build.mjs")
    print("ORACLE diff refreshed index",alternate.read_bytes()!=before)
    print("PASS Git diff --quiet for decoder package and site/build.mjs")
    run(attached,names,1)
    assert all((attached/name).read_bytes()==data for name,data in actual.items())
    assert index(attached).read_bytes()==before and index(detached).read_bytes()==sibling
    assert (repo/".git/index").read_bytes()==primary_index and (repo/".git/HEAD").read_bytes()==primary
    print("PASS repeat refused and all three indexes preserved")
