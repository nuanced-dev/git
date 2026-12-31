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
    git("worktree","add","--no-checkout","--detach",detached,"HEAD")
    print("SOURCE two Git worktrees over public experiments history")

    import cli
    git("read-tree","HEAD")
    common = repo/".git"
    admin = common/"worktrees"
    main = (common/"index").read_bytes()

    def run(root,rev,status=0):
        r = subprocess.run([sys.executable,"-B",here/"cli.py","read-tree",rev],cwd=root,
                           capture_output=True,env=isolated,timeout=300)
        assert r.returncode==status and not r.stdout,r.stderr

    lock = admin/"review/index.lock"
    lock.write_bytes(b"held")
    run(attached,"HEAD",128)
    assert lock.read_bytes()==b"held"
    lock.unlink()
    run(attached,"HEAD~3",128)
    assert not lock.exists() and not (admin/"review/index").exists()
    print("PASS held lock and excessive depth refused without an index")
    saved = {}
    for root,rev,count,tree in [(attached,"HEAD~0",2349,new),(detached,"HEAD~1",2336,old)]:
        target = admin/root.name/"index"
        assert not target.exists()
        run(root,rev)
        saved[target] = target.read_bytes()
        run(root,rev,128)
        assert not (target.parent/"index.lock").exists()
        alt = Path(tmp)/(root.name+".oracle")
        def oracle(*args):
            return subprocess.check_output(["/git/git",*args],cwd=root,
                                           env=dict(os.environ,GIT_INDEX_FILE=str(alt)))
        oracle("read-tree",rev)
        listing = git("-C",root,"ls-files","-sz")
        assert listing==oracle("ls-files","-sz") and listing.count(b"\0")==count
        assert oracle("write-tree")==tree.encode()+b"\n"
        alt.write_bytes(saved[target])
        assert oracle("write-tree")==tree.encode()+b"\n"
        assert all(p.read_bytes()==b for p,b in saved.items())
        print("MATCH",root.name,rev,count,"entries",len(listing),"listing bytes")
        print("TREE",root.name,tree)
    assert (common/"index").read_bytes()==main and (common/"HEAD").read_bytes()==primary
    print("PASS existing indexes refused, primary and sibling indexes preserved")
    h = bytes.fromhex(git("rev-parse","HEAD:site/build.mjs").decode().strip())
    rows = [(b"site/build.mjs",h)]
    index = cli.encode(rows)
    line = new.encode()+b"\n"
    data = line+new.encode()+cli.source(rows)+index[12:-20]
    subprocess.run([here/"candidate"],input=data,check=True)
    for pos in (40,41,82,-2):
        bad = bytearray(data)
        bad[pos] ^= 1
        r = subprocess.run([here/"candidate"],input=bad,capture_output=True)
        assert r.returncode==2 and not r.stdout
    print("PASS malformed root line, traversal ID, source ID and record tail refused")
