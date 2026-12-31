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
    git("-C",root,"read-tree","HEAD")
    index = admin/"index"
    lock = admin/"index.lock"
    site = "site/build.mjs"
    source = root/site
    source.parent.mkdir()
    working = b"local draft\n"
    source.write_bytes(working)
    main = "refs/heads/main"
    review = "refs/heads/verified-git"
    flags = ["--literal-pathspecs","restore","--staged"]
    def run(branch,code=128):
        r = subprocess.run([sys.executable,"-B",here/"cli.py",*flags,"--source="+branch,"--",site],
                           cwd=root,env=isolated,capture_output=True,timeout=180)
        assert (r.returncode,r.stdout)==(code,b""),r.stderr
    original = index.read_bytes()
    lock.write_bytes(b"held")
    run(main)
    assert lock.read_bytes()==b"held" and index.read_bytes()==original
    lock.unlink()
    for bad in ("refs/heads/missing","main","refs/heads/../main"):
        run(bad)
        assert not lock.exists() and index.read_bytes()==original
    print("PASS held lock, missing branch and unsafe sources preserved the index")
    p = site.encode()
    branch = main.encode()
    oid = git("rev-parse",main+":"+site).strip()
    arg = branch+b":"+p
    head = new.encode()+b"\n"
    request = new.encode()+b":"+p
    def payload(a,b,h,q,r,row):
        packet = h+oid+len(q).to_bytes(2,"big")+q+r
        return cli.fields((a,b),packet+cli.source([(p,b"x"*20)])+cli.source([(p,row)]))
    values = [arg,branch,head,p,request,bytes.fromhex(oid.decode())]
    subprocess.run([here/"candidate"],input=payload(*values),check=True)
    for i,v in [(0,arg+b"x"),(1,review.encode()),(2,old.encode()+b"\n"),(3,b"x"+p[1:]),
                (4,request[:-1]+b"x"),(5,b"z"*20)]:
        bad = values.copy()
        bad[i] = v
        r = subprocess.run([here/"candidate"],input=payload(*bad),capture_output=True)
        assert r.returncode==2 and not r.stdout
    print("PASS crossed branch, root, request, path and replacement ID refused")
    alt = Path(tmp)/"alternate"
    def oracle(*args):
        return subprocess.run(["/git/git",*args],cwd=root,capture_output=True,check=True,
                              env=dict(os.environ,GIT_INDEX_FILE=str(alt))).stdout
    for branch in (main,review):
        target = git("show",branch+":"+site)
        alt.write_bytes(index.read_bytes())
        run(branch,0)
        assert git("-C",root,"show",":"+site)==target and source.read_bytes()==working
        oracle(*flags,"--source="+branch,"--",site)
        listing = oracle("ls-files","-sz")
        assert listing==git("-C",root,"ls-files","-sz")
        names = [r[50:] for r in listing.split(b"\0")[:-1]]
        end = 12+sum((62+len(p)+8)//8*8 for p in names)
        assert len(names)==2336 and index.read_bytes()[:-20]==alt.read_bytes()[:end]
        for cached in (True,False):
            args = ["diff"]+(["--cached"] if cached else [])+["--name-status","-z","--",site]
            expected = b"" if cached and branch==review else b"M\0"+p+b"\0"
            assert oracle(*args)==git("-C",root,*args)==expected
        assert not lock.exists() and metadata()==before and git("show-ref")==refs
        print("MATCH",branch,len(names),"complete records",len(target),"staged bytes")
    assert (common/"HEAD").read_bytes()==primary and (common/"index").read_bytes()==initial
    print("PASS staged diff clean after return, working draft and primary index preserved")
