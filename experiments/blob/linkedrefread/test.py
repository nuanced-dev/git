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


with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)/"candidate"
    base.mkdir()
    repo = base/"repo"
    repo.mkdir()
    git("init","-q","--template=","--object-format=sha1","-b","main")
    git("config","core.logAllRefUpdates","false")
    subprocess.run(["/git/git","unpack-objects","-q"],cwd=repo,
                   stdin=sys.stdin.buffer,check=True)
    old = "a63b22ed16404665f01c5fb49c7b5c1249312f4c"
    new = "d7e2f97d5415c4f43fcaa9e022a4cbfb16b4e983"
    empty = git("mktree").strip().decode()
    tip = commit(new,commit(old,commit(empty)))
    git("update-ref","refs/heads/main",tip)
    primary = (repo/".git/HEAD").read_bytes()
    import cli
    git("read-tree","HEAD")
    initial = (repo/".git/index").read_bytes()
    common = repo/".git"
    heads = common/"refs/heads"
    admin = common/"worktrees/review"
    root = base/"review"
    def setup(tool,*args):
        subprocess.run([sys.executable,"-B",here.parent/tool/"cli.py",*args],
                       cwd=repo,env=isolated,check=True)
    setup("pastbranch","branch","verified-git","HEAD~1")
    setup("linkedattach","worktree","add","--no-checkout","review","verified-git")
    parent = git("rev-parse","HEAD~1")
    line = tip+b"\n"
    assert parent!=line
    refs = git("show-ref")
    def metadata():
        return [p.read_bytes() for p in (root/".git",admin/"gitdir",admin/"commondir",admin/"HEAD")]
    before = metadata()
    os.environ["GIT_OPTIONAL_LOCKS"] = "0"
    index = admin/"index"
    lock = admin/"index.lock"
    site = "site/build.mjs"
    source = root/site
    source.parent.mkdir()
    working = b"local draft\n"
    source.write_bytes(working)
    main = "refs/heads/main"
    review = "refs/heads/verified-git"
    def run(branch,status):
        r = subprocess.run([sys.executable,"-B",here/"cli.py","read-tree",branch],
                           cwd=root,capture_output=True,env=isolated,timeout=300)
        assert r.returncode==status and not r.stdout,r.stderr

    assert not index.exists()
    lock.write_bytes(b"held")
    run(main,128)
    assert lock.read_bytes()==b"held" and not index.exists()
    lock.unlink()
    for branch in ("refs/heads/missing","main","refs/heads/../main"):
        run(branch,128)
        assert not lock.exists() and not index.exists()
    print("PASS held lock, missing branch and unsafe names refused before installation")
    h = bytes.fromhex(git("rev-parse","HEAD:site/build.mjs").decode().strip())
    rows = [(site.encode(),h)]
    header = cli.fields(main.encode(),b"main")
    body = new.encode()+b"\n"+new.encode()+cli.source(rows)+cli.encode(rows)[12:-20]
    subprocess.run([here/"candidate"],input=header+body,check=True)
    for pos in (2, len(header)-1, len(header)+40, len(header)+41, len(header)+82, -2):
        bad = bytearray(header+body)
        bad[pos] ^= 1
        r = subprocess.run([here/"candidate"],input=bad,capture_output=True)
        assert r.returncode==2 and not r.stdout
    print("PASS mismatched names, bad root line, wrong tree, ID and record tail refused")
    run(main,0)
    saved = index.read_bytes()
    run(review,128)
    assert not lock.exists() and index.read_bytes()==saved
    alt = Path(tmp)/"oracle"
    def oracle(*args):
        return subprocess.check_output(["/git/git",*args],cwd=root,
                                       env=dict(os.environ,GIT_INDEX_FILE=str(alt)))
    oracle("read-tree",main)
    listing = git("-C",root,"ls-files","-sz")
    assert listing==oracle("ls-files","-sz") and listing.count(b"\0")==2349
    assert oracle("write-tree")==new.encode()+b"\n"
    alt.write_bytes(saved)
    assert oracle("write-tree")==new.encode()+b"\n"
    print("MATCH",main,2349,"entries",len(listing),"listing bytes")
    print("TREE",new)
    for branch,counts in [(main,(0,0,0)),(review,(13,2,0))]:
        flags = ["diff","--cached","--name-status","-z","--no-renames",branch]
        data = subprocess.check_output([sys.executable,"-B",here.parent/"linkedrefcached/cli.py",*flags],
                                       cwd=root,env=isolated,timeout=300)
        assert data==git("-C",root,*flags)
        codes = data.split(b"\0")[:-1:2]
        assert tuple(codes.count(c) for c in (b"A",b"M",b"D"))==counts
        print("DIFF",branch,len(data),"bytes",counts[0],"added",counts[1],"modified")
    assert (common/"HEAD").read_bytes()==primary and (common/"index").read_bytes()==initial
    assert index.read_bytes()==saved and source.read_bytes()==working
    assert metadata()==before and git("show-ref")==refs and git("-C",root,"rev-parse","HEAD")==parent
    print("PASS existing index refused, working draft, refs and primary index preserved")
