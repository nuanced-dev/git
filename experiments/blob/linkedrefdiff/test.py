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
    main = "refs/heads/main"
    review = "refs/heads/verified-git"
    def check(a,b,label,counts):
        args = ["diff","--name-status","-z","--no-renames",a,b]
        expected = subprocess.run(["/git/git",*args],cwd=root,capture_output=True)
        actual = subprocess.run([sys.executable,"-B",here/"cli.py",*args],cwd=root,
                                env=isolated,capture_output=True,timeout=300)
        assert (actual.returncode,actual.stdout)==(expected.returncode,expected.stdout),actual.stderr
        if counts is None:
            assert actual.returncode==128 and not actual.stdout
            print("MATCH absent branch exit 128")
            return
        assert actual.returncode==0
        codes = actual.stdout.split(b"\0")[:-1:2]
        totals = tuple(codes.count(c) for c in (b"A",b"M",b"D"))
        assert totals==counts
        print("MATCH",label,len(actual.stdout),"bytes",totals[0],"added",totals[1],"modified",totals[2],"deleted")

    a,b = old.encode(),new.encode()
    roots = a+b"\n"+a+b+b"\n"+b
    p,h = b"site/build.mjs",git("rev-parse","HEAD:site/build.mjs").strip()
    row = cli.row(p,b"",h)
    def batch(ids,rows):
        return cli.batch(ids,b"",[],[(p,h)],rows)
    assert batch(roots,row)==b"A\0"+p+b"\0"
    for ids,rows in [(roots[:41]+b+roots[81:],row),(roots[:-40]+a,row),
                     (a+b" "+roots[41:],row),(roots,row[:-1]+b"x"),(roots,row+row)]:
        try:
            batch(ids,rows)
        except subprocess.CalledProcessError as err:
            assert err.returncode==2 and not err.output
        else:
            raise AssertionError("accepted forged batch")
    print("PASS swapped traversal IDs, missing LF, altered path and duplicate row refused")
    check(review,"refs/heads/missing","absent",None)
    check(review,main,"forward",(13,2,0))
    check(main,review,"reverse",(0,2,13))
    check(main,main,"same",(0,0,0))
    git("update-ref",main,parent.strip(),tip)
    check(review,main,"moved",(0,0,0))
    git("update-ref",main,tip,parent.strip())
    check(review,main,"restored",(13,2,0))
    assert metadata()==before and git("show-ref")==refs
    assert (common/"HEAD").read_bytes()==primary and (common/"index").read_bytes()==initial
    assert not (admin/"index").exists()
    print("PASS primary HEAD, index and sibling metadata preserved")
