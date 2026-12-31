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




flags = ["--literal-pathspecs","restore","--staged"]
os.environ["GIT_OPTIONAL_LOCKS"] = "0"

def run(root,path,status=0,depth=1):
    r = subprocess.run([sys.executable,"-B",here/"cli.py",*flags,f"--source=HEAD~{depth}","--",path],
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
    lock.write_bytes(b"held")
    run(attached,site,128)
    assert lock.read_bytes()==b"held"
    lock.unlink()
    marker = attached/".git"
    saved = marker.read_bytes()
    marker.write_bytes((detached/".git").read_bytes())
    run(attached,site,128)
    marker.write_bytes(saved)
    assert index.read_bytes()==before and not lock.exists()
    run(attached,site,128,3)
    assert index.read_bytes()==before and not lock.exists()
    print("PASS held lock, sibling marker and excessive depth refused")
    prior = (detached/site).read_bytes()
    assert prior!=original
    staged = original+b"\n// linked edit\n"
    source.write_bytes(staged)
    subprocess.run([sys.executable,"-B",here.parent/"linkedadd/cli.py","--literal-pathspecs","add","--",site],
                   cwd=attached,check=True,env=isolated)
    working = staged+b"// working\n"
    source.write_bytes(working)
    assert git("-C",attached,"show",":"+site)==staged
    print("SOURCE site HEAD, staged and working bytes",len(original),len(staged),len(working))
    alt = Path(tmp)/"alternate"
    def oracle(*args):
        return subprocess.run(["/git/git",*args],cwd=attached,capture_output=True,check=True,
                              env=dict(os.environ,GIT_INDEX_FILE=str(alt))).stdout

    for depth,target in [(1,prior),(0,original)]:
        alt.write_bytes(index.read_bytes())
        assert run(attached,site,depth=depth)==b""
        assert git("-C",attached,"show",":"+site)==target
        assert source.read_bytes()==working
        oracle(*flags,f"--source=HEAD~{depth}","--",site)
        listing = oracle("ls-files","-sz")
        assert listing==git("-C",attached,"ls-files","-sz")
        names = [r[50:] for r in listing.split(b"\0")[:-1]]
        end = 12+sum((62+len(p)+8)//8*8 for p in names)
        assert len(names)==2349 and index.read_bytes()[:-20]==alt.read_bytes()[:end]
        for cached,expected in [(["--cached"],b"M\0"+site.encode()+b"\0" if depth else b""),([],b"M\0"+site.encode()+b"\0")]:
            args = ["diff",*cached,"--name-status","-z","--",site]
            assert oracle(*args)==git("-C",attached,*args)==expected
        assert not lock.exists() and preserved==[p.read_bytes() for p in siblings]
        print("MATCH",f"HEAD~{depth}",len(names),"complete records",len(target),"staged bytes")
    assert (repo/".git/HEAD").read_bytes()==primary and (detached/site).read_bytes()==prior
    print("PASS clean staged diff, working edit preserved, sibling indexes unchanged")
    from cli import packet
    parent = git("rev-parse","HEAD~1")
    chain = packet(repo/".git/objects",tip+b"\n",1)
    data = bytes([1])+old.encode()+b"\n"+parent+chain
    assert subprocess.check_output([here/"candidate"],input=data)==old.encode()+b"\n"
    for pos in (0,1,42,83):
        bad = bytearray(data)
        bad[pos] ^= 1
        r = subprocess.run([here/"candidate"],input=bad,capture_output=True)
        assert r.returncode==2 and not r.stdout
    print("PASS mismatched source depth, root, ancestor and chain depth refused")
