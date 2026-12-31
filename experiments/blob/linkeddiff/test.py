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




os.environ["GIT_OPTIONAL_LOCKS"] = "0"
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

    site = "site/build.mjs"
    git("read-tree","HEAD")
    for checkout in (attached,detached):
        git("-C",checkout,"read-tree","HEAD")
        git("-C",checkout,"checkout-index","-u","--",site)
    admin = repo/".git/worktrees/review"
    index = admin/"index"
    lock = admin/"index.lock"
    siblings = [repo/".git/index",repo/".git/worktrees/prior/index"]
    preserved = [p.read_bytes() for p in siblings]
    source = attached/site
    original = source.read_bytes()
    before = index.read_bytes()
    def compare(label,depth,modified,checkout=attached):
        args = ["--literal-pathspecs","diff","--cached","--name-status","-z","--no-renames",
                f"HEAD~{depth}","--",site]
        saved = index.read_bytes()
        data = subprocess.check_output([sys.executable,"-B",here/"cli.py",*args],cwd=checkout,env=isolated)
        assert data==git("-C",checkout,*args)==(b"M\0"+site.encode()+b"\0" if modified else b"")
        assert saved==index.read_bytes() and preserved==[p.read_bytes() for p in siblings]
        print("MATCH",label,args[6],repr(data))

    compare("initial",0,False)
    compare("initial",1,True)
    compare("detached",0,False,detached)
    source.write_bytes(original+b"// staged\n")
    subprocess.run([sys.executable,"-B",here.parent/"linkedadd/cli.py","--literal-pathspecs","add","--",site],
                   cwd=attached,check=True,env=isolated)
    working = (detached/site).read_bytes()
    source.write_bytes(working)
    compare("edited",0,True)
    compare("edited",1,True)
    print("PASS working file equals parent while staged bytes differ")
    subprocess.run([sys.executable,"-B",here.parent/"linkedpast/cli.py","--literal-pathspecs","restore",
                    "--staged","--source=HEAD~1","--",site],cwd=attached,check=True,env=isolated)
    compare("restored",0,True)
    compare("restored",1,False)
    assert source.read_bytes()==working and (repo/".git/HEAD").read_bytes()==primary
    assert not lock.exists()
    print("PASS comparisons preserved all three indexes and the working file")
    p = site.encode()
    oldid = git("rev-parse","HEAD:"+site).strip()
    staged = git("-C",attached,"rev-parse",":"+site).strip()
    row = git("-C",attached,"ls-files","-sz","--",site)
    data = new.encode()+b"\n"+staged+len(p).to_bytes(2,"big")+oldid+p+new.encode()+b":"+p+row
    assert subprocess.check_output([here/"candidate"],input=data)==b"M\0"+p+b"\0"
    for pos in (41,123,123+len(p),-2,-1):
        bad = bytearray(data)
        bad[pos] ^= 1
        result = subprocess.run([here/"candidate"],input=bad,capture_output=True)
        assert result.returncode==2 and not result.stdout
    print("PASS wrong stage ID, path, root, row name and terminator refused")
