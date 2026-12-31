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
    sys.path.insert(0,str(here.parent))
    from largeblob.cli import blob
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
    msg = b"Import site and recursive tree sources"
    def run(revision,code,branch=b"verified-git"):
        r = subprocess.run([sys.executable,"-B",here.parent/"linkedpairadvance/cli.py",branch,revision,"-m",msg],cwd=root,
                           capture_output=True,env=isolated,timeout=1200)
        assert r.returncode==code,r.stderr
        if code:
            assert not r.stdout
        return r.stdout

    run(tip,2)
    subprocess.run([sys.executable,"-B",here.parent/"linkedrefpair/cli.py",*flags,"--source="+main,"--",first,site],
                   cwd=root,env=isolated,check=True,timeout=300)
    saved = index.read_bytes()
    listing = subprocess.check_output([sys.executable,"-B",here.parent/"linkedstage/cli.py","ls-files","-sz"],cwd=root,env=isolated)
    assert listing==git("-C",root,"ls-files","-sz")
    rows = {r[50:]:r+b"\0" for r in listing.split(b"\0")[:-1]}
    assert len(rows)==2337
    branch = b"verified-git"
    ref = heads/"verified-git"
    held = heads/"verified-git.lock"
    held.write_bytes(b"occupied")
    run(parent.strip(),2)
    assert held.read_bytes()==b"occupied"
    held.unlink()
    run(parent.strip(),2,b"main")
    assert git("show-ref")==refs and index.read_bytes()==saved
    print("PASS stale parent, held lock and wrong branch refused")
    staged = [blob(common/"objects",rows[name][7:47]) for name in (p,q)]
    alt = Path(tmp)/"index-copy"
    alt.write_bytes(saved)
    objects = Path(tmp)/"oracle-objects"
    shutil.copytree(common/"objects",objects)
    def oracle(*args):
        return subprocess.check_output(["/git/git",*args],cwd=root,
                    env=dict(os.environ,GIT_INDEX_FILE=str(alt),GIT_OBJECT_DIRECTORY=str(objects)))
    print("START paired child on",len(rows),"entries with two independent drafts")
    result = run(parent.strip(),0)
    child = result.strip()
    body = git("cat-file","commit",child)
    tree = git("rev-parse",child+b"^{tree}").strip().decode()
    assert body.startswith(b"tree "+tree.encode()+b"\nparent "+parent)
    assert git("rev-list","--parents","-1",child)==child+b" "+parent
    assert tree not in (old,new)
    content = [git("show",child+b":"+path.encode()) for path in (first,site)]
    assert content==[git("show",main+":"+path) for path in (first,site)]
    assert content[0]!=draft.read_bytes() and content[1]!=source.read_bytes()
    print("READBACK",len(content[0]),"site bytes and",len(content[1]),"Rust bytes")
    actual = git("ls-tree","-r","-z",tree)
    assert actual.count(b"\0")==len(rows)
    expected = b"A\0"+q+b"\0M\0"+p+b"\0"
    assert git("diff-tree","-r","-z","--no-renames","--name-status",parent.strip(),child)==expected
    git("fsck","--strict","--no-dangling",child)
    assert tree.encode()+b"\n"==oracle("write-tree")
    assert result==oracle("commit-tree",tree,"-p",parent.strip(),"-m",msg)
    assert body==oracle("cat-file","commit",child)
    print("PARENT",parent.strip().decode())
    print("CHILD",child.decode())
    print("MATCH Git commit-tree",len(body),"commit bytes and identical ID")
    assert actual==oracle("ls-tree","-r","-z",tree)
    print("MATCH Git write-tree",tree,len(rows),"paths")
    print("PASS strict fsck and diff-tree with one addition and one modification")
    assert metadata()==before and git("show-ref")==refs.replace(parent.strip()+b" refs/heads/verified-git",child+b" refs/heads/verified-git")
    assert git("-C",root,"rev-parse","HEAD")==result and git("rev-parse","HEAD")==line
    assert not any(p.exists() for p in (held,common/"logs",admin/"logs"))
    assert (common/"HEAD").read_bytes()==primary and (common/"index").read_bytes()==initial
    assert source.read_bytes()==working and draft.read_bytes()==b"site draft\n"
    assert index.read_bytes()==saved and not lock.exists()
    print("PASS both drafts, main and indexes preserved")
    check = Path(tmp)/"oracle.git"
    git("init","--bare","-q","--template=","--object-format=sha1",check)
    def reference(*args):
        return subprocess.run(["/git/git","--git-dir",check,*args],check=True,capture_output=True,
                              env=dict(os.environ,GIT_OBJECT_DIRECTORY=str(objects))).stdout
    reference("update-ref","refs/heads/verified-git",parent.strip())
    reference("update-ref","refs/heads/verified-git",child,parent.strip())
    assert (check/"refs/heads/verified-git").read_bytes()==ref.read_bytes()==result
    print("MATCH Git update-ref in separate repository and linked HEAD readback")
    head = before[-1]
    flags = bytes([len(head),len(branch),2])+len(body).to_bytes(2,"big")
    packet = tree.encode()+parent.strip()+b"\n"+flags+parent.strip()+parent.strip()+b"\n"+result+tree.encode()+b"\n"+head+branch+body+body
    assert subprocess.check_output([here.parent/"linkedpairadvance/candidate"],input=packet)==result
    for pos in (0,40,-1):
        bad = bytearray(packet)
        bad[pos] ^= 1
        r = subprocess.run([here.parent/"linkedpairadvance/candidate"],input=bad,capture_output=True)
        assert r.returncode==2 and not r.stdout
    print("PASS wrong root, mismatched linked revision and altered stored child refused")

    setup("linkedcreate","worktree","add","--detach","--no-checkout","replica",child)
    replica = base/"replica"
    def fresh(tool,*args,data=b""):
        return subprocess.check_output([sys.executable,"-B",here.parent/tool/"cli.py",*args],
                                       cwd=replica,env=isolated,input=data)
    fresh("linkedrefread","read-tree",review)
    fresh_index = common/"worktrees/replica/index"
    frozen = fresh_index.read_bytes()
    fresh_rows = fresh("linkedstage","ls-files","-sz")
    assert fresh_rows==listing==git("-C",replica,"ls-files","-sz")
    other = {r[50:]:r+b"\0" for r in fresh_rows.split(b"\0")[:-1]}
    requests = fresh("linkedfiles","--literal-pathspecs","ls-files","-z","--",p,q)
    assert requests==q+b"\0"+p+b"\0"
    fresh("linkedpopulate","checkout-index","-z","--stdin",data=requests)
    copies = [(replica/name).read_bytes() for name in (first,site)]
    assert copies==content==staged
    assert git("-C",replica,"rev-parse","HEAD")==result
    assert (common/"worktrees/replica/HEAD").read_bytes()==result
    print("MATCH detached sibling",len(other),"stage rows and",sum(map(len,copies)),"bytes across two files")
    def record(k,name):
        return [name,rows[name][7:47],rows[name],other[name],staged[k],content[k],copies[k],(root/os.fsdecode(name)).read_bytes()]
    def verify(fields,code):
        packet = b"".join(len(v).to_bytes(4,"big")+v for v in fields)
        r = subprocess.run([here/"candidate"],input=packet,capture_output=True)
        assert (r.returncode,r.stdout)==(code,b"")
    left,right = record(0,p),record(1,q)
    verify(left+right,0)
    verify(left+left,2)
    for pos in (3,6,11,14,15):
        bad = left+right
        bad[pos] = bad[14] if pos==15 else bad[pos]+b"!"
        verify(bad,2)
    print("PASS duplicate path, altered rows, changed copies and draft substitution refused")
    assert source.read_bytes()==working and draft.read_bytes()==b"site draft\n"
    assert fresh_index.read_bytes()==frozen and index.read_bytes()==saved and (common/"index").read_bytes()==initial
    print("PASS both original drafts and three indexes preserved through checkout")
