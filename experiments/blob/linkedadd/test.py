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




flags = ["--literal-pathspecs","add","--"]
os.environ["GIT_OPTIONAL_LOCKS"] = "0"

def run(root,path,status=0):
    r = subprocess.run([sys.executable,"-B",here/"cli.py",*flags,path],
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

    decoder = "blob/trees/src/lib.rt"
    git("read-tree","HEAD")
    for checkout in (attached,detached):
        git("-C",checkout,"read-tree","HEAD")
        git("-C",checkout,"checkout-index","-u","--",decoder)
    admin = repo/".git/worktrees/review"
    index = admin/"index"
    lock = admin/"index.lock"
    siblings = [repo/".git/index",repo/".git/worktrees/prior/index"]
    preserved = [p.read_bytes() for p in siblings]
    source = attached/decoder
    original = source.read_bytes()
    before = index.read_bytes()
    lock.write_bytes(b"held")
    run(attached,decoder,128)
    assert lock.read_bytes()==b"held"
    lock.unlink()
    marker = attached/".git"
    saved = marker.read_bytes()
    marker.write_bytes((detached/".git").read_bytes())
    run(attached,decoder,128)
    marker.write_bytes(saved)
    assert index.read_bytes()==before and not lock.exists()
    print("PASS held lock and sibling marker refused before staging")
    fields = [saved,(admin/"gitdir").read_bytes(),os.fsencode(admin),os.fsencode(marker),
              (admin/"commondir").read_bytes(),os.fsencode(index),os.fsencode(lock)]
    for i in (5,6):
        wrong = fields.copy()
        wrong[i] = wrong[i].replace(b"/review/",b"/prior/")
        data = b"".join(len(x).to_bytes(2,"big")+x for x in wrong[:-1])+wrong[-1]
        r = subprocess.run([here/"candidate"],input=data,capture_output=True)
        assert r.returncode==2
    print("PASS cross-worktree index and lock destinations refused")
    alt = Path(tmp)/"alternate"
    def oracle(*args):
        return subprocess.run(["/git/git",*args],cwd=attached,capture_output=True,check=True,
                              env=dict(os.environ,GIT_INDEX_FILE=str(alt))).stdout

    for label,body in (("edit",original+b"\n// linked edit\n"),("restore",original)):
        source.write_bytes(body)
        alt.write_bytes(index.read_bytes())
        assert run(attached,decoder)==b""
        assert git("-C",attached,"show",":"+decoder)==body==source.read_bytes()
        oracle(*flags,decoder)
        listing = oracle("ls-files","-sz")
        assert listing==git("-C",attached,"ls-files","-sz")
        names = [r[50:] for r in listing.split(b"\0")[:-1]]
        end = 12+sum((62+len(p)+8)//8*8 for p in names)
        assert len(names)==2349 and index.read_bytes()[:-20]==alt.read_bytes()[:end]
        args = ["diff","--cached","--name-status","-z"]
        assert oracle(*args)==git("-C",attached,*args)==(b"" if body==original else b"M\0"+decoder.encode()+b"\0")
        assert not lock.exists() and preserved==[p.read_bytes() for p in siblings]
        print("MATCH",label,len(names),"complete records",len(body),"staged bytes")
    assert (repo/".git/HEAD").read_bytes()==primary and (detached/decoder).read_bytes()==original
    print("PASS staged readback before Git add and unchanged primary and sibling indexes")
