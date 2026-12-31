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
    flags = ["diff","--cached","--name-status","-z","--no-renames"]
    def check(label,branch,counts):
        prior = index.read_bytes()
        out = subprocess.run([sys.executable,"-B",here/"cli.py",*flags,branch],
                             cwd=root,env=isolated,capture_output=True,timeout=300)
        ref = subprocess.run(["/git/git",*flags,branch],cwd=root,capture_output=True)
        assert out.returncode==ref.returncode==(128 if counts is None else 0), (out.stderr,ref.stderr)
        assert out.stdout==ref.stdout and index.read_bytes()==prior
        assert source.read_bytes()==working and metadata()==before and git("show-ref")==refs
        if counts is None:
            assert not out.stdout
            print("MATCH missing branch exit 128")
            return
        codes = out.stdout.split(b"\0")[:-1:2]
        assert tuple(codes.count(c) for c in (b"A",b"M",b"D"))==counts
        print("MATCH",label,branch,len(out.stdout),"bytes",counts[1],"modified",counts[2],"deleted")

    p,h = site.encode(),git("rev-parse","HEAD:"+site).strip()
    raw = b"100644 "+h+b" 0\t"+p+b"\0"
    def batch(branch,name,line,root,stage):
        return cli.batch(cli.fields(branch,name),line,root,b"",[],[(p,h)],stage,cli.row(p,b"",h))
    values = [main.encode(),b"main",new.encode()+b"\n",new.encode(),raw]
    assert batch(*values)==b"A\0"+p+b"\0"
    for i,v in [(0,review.encode()),(1,b"other"),(2,new.encode()+b" "),(3,old.encode()),
                (4,raw[:-2]+b"x\0"),(4,raw+raw)]:
        bad = values.copy()
        bad[i] = v
        try:
            batch(*bad)
        except subprocess.CalledProcessError as err:
            assert err.returncode==2 and not err.output
        else:
            raise AssertionError("accepted forged input")
    print("PASS crossed names, bad LF, wrong root, altered and duplicate records refused")
    check("missing","refs/heads/missing",None)
    check("before",main,(0,2,13))
    check("before",review,(0,0,0))
    subprocess.run([sys.executable,"-B",here.parent/"linkedrefrestore/cli.py","--literal-pathspecs",
                    "restore","--staged","--source="+main,"--",site],cwd=root,env=isolated,check=True)
    assert git("-C",root,"show",":"+site)==git("show",main+":"+site)
    check("after",main,(0,1,13))
    check("after",review,(0,1,0))
    assert (common/"HEAD").read_bytes()==primary and (common/"index").read_bytes()==initial
    assert not lock.exists()
    print("PASS comparisons preserved both indexes, refs and working draft")
