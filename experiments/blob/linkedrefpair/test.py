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
    site = "blob/recursivetree/main.rs"
    source = root/site
    source.parent.mkdir(parents=True)
    working = b"local draft\n"
    source.write_bytes(working)
    main = "refs/heads/main"
    review = "refs/heads/verified-git"
    flags = ["--literal-pathspecs","restore","--staged"]
    first = "site/build.mjs"
    draft = root/first
    draft.parent.mkdir()
    draft.write_bytes(b"site draft\n")
    def run(branch,code=128,second=site):
        r = subprocess.run([sys.executable,"-B",here/"cli.py",*flags,"--source="+branch,"--",first,second],
                           cwd=root,env=isolated,capture_output=True,timeout=300)
        assert (r.returncode,r.stdout)==(code,b""),r.stderr
    original = index.read_bytes()
    lock.write_bytes(b"held")
    run(main)
    assert lock.read_bytes()==b"held" and index.read_bytes()==original
    lock.unlink()
    for branch,second in [(main,"missing.rs"),(main,first),(review,site),("refs/heads/missing",site)]:
        run(branch,second=second)
        assert not lock.exists() and index.read_bytes()==original
    print("PASS missing second path left the first entry unchanged")
    print("PASS held lock, duplicate path and missing branch refused")
    p,q = first.encode(),site.encode()
    branch = main.encode()
    head = new.encode()
    h,k = [git("rev-parse",main+":"+x).strip() for x in (first,site)]
    header = [branch,head+b"\n",branch+b":"+p,p,head+b":"+p,h,branch+b":"+q,q,head+b":"+q,k]
    xs = [(p,b"x"*20)]
    mid = [(p,bytes.fromhex(h.decode()))]
    ys = [(q,bytes.fromhex(k.decode()))]+mid
    def probe(fields,prior,middle,final,code):
        packet = cli.fields(fields,cli.source(prior)+cli.source(middle)+cli.source(final))
        r = subprocess.run([here/"candidate"],input=packet,capture_output=True)
        assert r.returncode==code and not r.stdout
    probe(header,xs,mid,ys,0)
    for i in (0,1,2,4,5,6,8,9):
        bad = header.copy()
        bad[i] = b"z"+bad[i][1:]
        probe(bad,xs,mid,ys,2)
    probe(header,xs,xs,ys,2)
    probe(header,xs,mid,ys[:1],2)
    print("PASS crossed requests, wrong IDs, stale intermediate and lost row refused")
    alt = Path(tmp)/"alternate"
    def oracle(*args):
        return subprocess.run(["/git/git",*args],cwd=root,capture_output=True,check=True,
                              env=dict(os.environ,GIT_INDEX_FILE=str(alt))).stdout
    assert not git("-C",root,"ls-files","-z","--",site)
    target = git("show",main+":"+site)
    updated = git("show",main+":"+first)
    assert updated!=git("-C",root,"show",":"+first)
    alt.write_bytes(original)
    run(main,0)
    assert git("-C",root,"show",":"+site)==target and source.read_bytes()==working
    assert git("-C",root,"show",":"+first)==updated
    oracle(*flags,"--source="+main,"--",first,site)
    listing = oracle("ls-files","-sz")
    assert listing==git("-C",root,"ls-files","-sz")
    names = [r[50:] for r in listing.split(b"\0")[:-1]]
    end = 12+sum((62+len(p)+8)//8*8 for p in names)
    saved = index.read_bytes()
    assert len(names)==2337 and names.count(p)==names.count(q)==1 and saved[:-20]==alt.read_bytes()[:end]
    print("MATCH",main,len(names),"complete records",len(updated),"+",len(target),"staged bytes")
    run(main)
    assert not lock.exists() and index.read_bytes()==saved
    for ref,counts in [(main,(0,1,12)),(review,(1,1,0))]:
        args = ["diff","--cached","--name-status","-z","--no-renames",ref]
        data = subprocess.check_output([sys.executable,"-B",here.parent/"linkedrefcached/cli.py",*args],
                                       cwd=root,env=isolated,timeout=300)
        assert data==oracle(*args)==git("-C",root,*args)
        codes = data.split(b"\0")[:-1:2]
        assert tuple(codes.count(c) for c in (b"A",b"M",b"D"))==counts
        if ref==review:
            assert data==b"A\0"+q+b"\0M\0"+p+b"\0"
        print("DIFF",ref,len(data),"bytes",counts[0],"added",counts[1],"modified",counts[2],"deleted")
    assert metadata()==before and git("show-ref")==refs
    assert (common/"HEAD").read_bytes()==primary and (common/"index").read_bytes()==initial
    assert source.read_bytes()==working and index.read_bytes()==saved
    assert draft.read_bytes()==b"site draft\n"
    print("PASS both working drafts, refs and primary index preserved")
