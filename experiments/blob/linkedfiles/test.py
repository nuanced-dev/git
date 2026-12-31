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
    r = subprocess.run([sys.executable,"-B",here.parent/"linkedpopulate/cli.py","checkout-index","-z","--stdin"],input=path,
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
    flags = ["--literal-pathspecs","ls-files","-z","--"]
    def select(root,*paths):
        return subprocess.check_output([sys.executable,"-B",here/"cli.py",*flags,*paths],
                                       cwd=root,env=isolated,timeout=240)

    paths = ("blob/trees","site/build.mjs")
    names = select(attached,*paths)
    assert names.count(b"\0")==15
    assert run(attached,names)==b""
    assert index(attached).read_bytes()==before and index(detached).read_bytes()==sibling
    print("PASS checked read-tree, ls-files and checkout-index with Git off PATH")
    print("SOURCE checked index with",git("-C",attached,"ls-files","-z").count(b"\0"),"entries")
    assert names==git("-C",attached,*flags,*paths)
    print("MATCH request",len(names),"bytes for 15 paths")
    for label,root,queries in [
        ("overlap",attached,("site/build.mjs","blob/trees/","blob/trees/src/lib.rt")),
        ("boundary",attached,("blob/tree",)),
        ("detached",detached,("blob/trees/src",)),
        ("full",attached,("blob",))]:
        result = select(root,*queries)
        assert result==git("-C",root,*flags,*queries)
        print("MATCH",label,result.count(b"\0"),"paths")
    p = b"site/build.mjs"
    row = git("-C",attached,"ls-files","-sz","--",p)
    record = cli.field(p)+row[7:47]+row
    query = b"\0"+cli.field(b"site")
    assert subprocess.check_output([here/"candidate"],input=query+record)==p+b"\0"
    for pos in (2,2+len(p),-2,-1):
        bad = bytearray(record)
        bad[pos] ^= 1
        out = subprocess.run([here/"candidate"],input=query+record+bad,capture_output=True)
        assert out.returncode==2 and not out.stdout
    print("PASS wrong name, ID, stage path and terminator refused without partial output")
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
