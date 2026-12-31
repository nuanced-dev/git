import os
import shutil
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
    p,q = first.encode(),site.encode()
    assert (p,q)==cli.PATHS
    def run(code):
        r = subprocess.run([sys.executable,"-B",here/"cli.py","write-tree"],cwd=root,
                           capture_output=True,env=isolated,timeout=900)
        assert r.returncode==code,r.stderr
        if code:
            assert not r.stdout
        return r.stdout

    prior = index.read_bytes()
    run(128)
    assert index.read_bytes()==prior
    subprocess.run([sys.executable,"-B",here.parent/"linkedrefpair/cli.py",*flags,"--source="+main,"--",first,site],
                   cwd=root,env=isolated,check=True,timeout=300)
    saved = index.read_bytes()
    listing = git("-C",root,"ls-files","-sz")
    rows = {r[50:]:r+b"\0" for r in listing.split(b"\0")[:-1]}
    assert len(rows)==2337
    fields = [new.encode()+b"\n"]
    for path in (p,q):
        request = new.encode()+b":"+path
        oid = git("rev-parse",request).strip()
        fields.extend([path,request,oid,rows[path]])
    def probe(values,code):
        r = subprocess.run([here/"candidate"],input=cli.packet(values,b""),capture_output=True)
        assert r.returncode==code and not r.stdout
    probe(fields,0)
    probe(fields[:5]+fields[1:5],2)
    for i in range(9):
        bad = fields.copy()
        bad[i] = b"z"+bad[i][1:]
        probe(bad,2)
    bad = fields.copy()
    bad[6] = old.encode()+b":"+q
    probe(bad,2)
    print("PASS missing path, duplicate paths, mixed roots, bad IDs and rows refused")
    alt = Path(tmp)/"index-copy"
    alt.write_bytes(saved)
    objects = Path(tmp)/"oracle-objects"
    shutil.copytree(common/"objects",objects)
    def oracle(*args):
        return subprocess.check_output(["/git/git",*args],cwd=root,
                    env=dict(os.environ,GIT_INDEX_FILE=str(alt),GIT_OBJECT_DIRECTORY=str(objects)))
    print("START write-tree on",len(rows),"entries with two independent drafts")
    result = run(0)
    tree = result.strip().decode()
    assert tree not in (old,new)
    content = [git("show",tree+":"+path) for path in (first,site)]
    assert content==[git("show",main+":"+path) for path in (first,site)]
    assert content[0]!=draft.read_bytes() and content[1]!=source.read_bytes()
    print("READBACK",len(content[0]),"site bytes and",len(content[1]),"Rust bytes")
    actual = git("ls-tree","-r","-z",tree)
    assert actual.count(b"\0")==len(rows)
    expected = b"A\0"+q+b"\0M\0"+p+b"\0"
    assert git("diff-tree","-r","-z","--no-renames","--name-status",old,tree)==expected
    git("fsck","--strict","--no-dangling",tree)
    assert result==oracle("write-tree")
    assert actual==oracle("ls-tree","-r","-z",tree)
    print("MATCH Git write-tree",tree,len(rows),"paths")
    print("PASS strict fsck and diff-tree with one addition and one modification")
    assert metadata()==before and git("show-ref")==refs
    assert (common/"HEAD").read_bytes()==primary and (common/"index").read_bytes()==initial
    assert source.read_bytes()==working and draft.read_bytes()==b"site draft\n"
    assert index.read_bytes()==saved and not lock.exists()
    print("PASS both drafts, refs and indexes preserved")
