import os
from pathlib import Path
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]
os.environ.update(GIT_OPTIONAL_LOCKS="0",GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null",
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




def run(root,path,status=0):
    r = subprocess.run([sys.executable,"-B",here.parent/"linkedpopulate/cli.py","checkout-index","-z","--stdin"],input=path,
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
    git("config","core.logAllRefUpdates","false")
    parent = commit(old,commit(empty))
    tip = commit(new,parent)
    git("update-ref","refs/heads/main",tip)
    primary = (repo/".git/HEAD").read_bytes()
    attached = Path(tmp)/"review"
    detached = Path(tmp)/"prior"
    git("update-ref","refs/heads/verified-git",tip)
    def register(pkg,*args):
        assert subprocess.check_output([sys.executable,"-B",here.parent/pkg/"cli.py",
                                        "worktree","add",*args],cwd=repo,env=isolated)==b""
    register("linkedattach","--no-checkout","review","verified-git")
    register("linkedcreate","--detach","--no-checkout","prior",parent)
    admin = repo/".git/worktrees"
    head = (admin/"review/HEAD").read_bytes()
    ref = (repo/".git/refs/heads/verified-git").read_bytes()
    prior = (admin/"prior/HEAD").read_bytes()
    def pair(branch,reference,other,expected,code):
        data = b"".join(len(x).to_bytes(2,"big")+x for x in (head,branch,reference,other))
        r = subprocess.run([here/"candidate"],input=data+expected,capture_output=True,env=isolated)
        assert (r.returncode,r.stdout)==(code,b"")
    name = b"verified-git"
    pair(name,ref,prior,parent+b"\n",0)
    pair(name,ref,ref,ref,2)
    pair(name,ref,prior,ref,2)
    pair(b"main",ref,prior,prior,2)
    pair(name,ref[:-1],prior,prior,2)
    assert ref==tip+b"\n"
    print("PASS registered both worktrees without Git and checked distinct HEADs")
    print("PASS equal revisions, wrong parent, wrong branch and missing LF refused")
    git("read-tree","HEAD")
    primary_index = (repo/".git/index").read_bytes()
    print("SOURCE attached tip and detached parent in two linked worktrees")

    def index(root):
        return repo/".git/worktrees"/root.name/"index"

    subprocess.run([sys.executable,"-B",here.parent/"linkedread/cli.py","read-tree","HEAD~0"],
                   cwd=detached,env=isolated,check=True,timeout=300)
    sibling_rows = subprocess.check_output([sys.executable,"-B",here.parent/"linkedstage/cli.py",
                                            "ls-files","-sz"],cwd=detached,env=isolated)
    check_index = dict(os.environ,GIT_INDEX_FILE=str(Path(tmp)/"parent-index"))
    subprocess.run(["/git/git","read-tree",parent],cwd=repo,env=check_index,check=True)
    assert sibling_rows==subprocess.check_output(["/git/git","ls-files","-sz"],cwd=repo,env=check_index)
    assert sibling_rows.count(b"\0")==2336
    print("MATCH detached parent 2336 entries")
    sibling = index(detached).read_bytes()
    subprocess.run([sys.executable,"-B",here.parent/"linkedread/cli.py","read-tree","HEAD~0"],
                   cwd=attached,env=isolated,check=True,timeout=300)
    before = index(attached).read_bytes()
    flags = ["--literal-pathspecs","ls-files","-z","--"]
    def select(root,*paths):
        return subprocess.check_output([sys.executable,"-B",here.parent/"linkedfiles/cli.py",*flags,*paths],
                                       cwd=root,env=isolated,timeout=240)

    paths = ("blob/trees",)
    names = select(attached,*paths)
    assert names.count(b"\0")==14
    assert run(attached,names)==b""
    assert index(attached).read_bytes()==before and index(detached).read_bytes()==sibling
    print("PASS checked read-tree, ls-files and checkout-index with Git off PATH")
    decoder = "blob/trees/src/lib.rt"
    p = decoder.encode()
    assert p in names.split(b"\0")
    source = attached/decoder
    original = source.read_bytes()
    alternate = Path(tmp)/"oracle-index"

    def oracle(*args):
        return subprocess.check_output(["/git/git",*args],cwd=attached,
                                       env=dict(os.environ,GIT_INDEX_FILE=str(alternate)))

    def checked(package,*args):
        return subprocess.check_output([sys.executable,"-B",here.parent/package/"cli.py",*args],
                                       cwd=attached,env=isolated,timeout=240)

    oracle("read-tree","HEAD")
    assert original==oracle("show","HEAD:"+decoder)
    print("SOURCE 14 working files including",decoder,len(original),"bytes")

    def stage(label,expected):
        listing = checked("linkedstage","ls-files","-sz")
        assert listing==oracle("ls-files","-sz") and listing.count(b"\0")==2349
        row, = [r+b"\0" for r in listing.split(b"\0") if r[50:]==p]
        assert oracle("show",":"+decoder)==expected
        print("MATCH",label,"2349 entries",row[7:47].decode())
        return row

    def status(label,xy):
        prior = index(attached).read_bytes()
        args = ["--literal-pathspecs","status","--porcelain=v1","-z","--untracked-files=no","--",decoder]
        result = checked("linkedstatus",*args)
        assert result==oracle(*args)==(xy+b" "+p+b"\0" if xy else b""),result
        assert index(attached).read_bytes()==prior
        print("STATUS",label,repr(result))

    start = stage("initial",original)
    status("checkout",b"")
    edit = original+b"\n// linked edit\n"
    source.write_bytes(edit)
    status("edit",b" M")
    add = ["--literal-pathspecs","add","--",decoder]
    assert checked("linkedadd",*add)==b""
    assert git("-C",attached,"show",":"+decoder)==edit
    oracle(*add)
    middle = stage("add",edit)
    status("add",b"M ")
    working = edit+b"// second edit\n"
    source.write_bytes(working)
    status("second",b"MM")
    restore = ["--literal-pathspecs","restore","--staged","--",decoder]
    assert checked("linkedrestore",*restore)==b""
    oracle(*restore)
    end = stage("restore",original)
    status("unstage",b" M")
    assert source.read_bytes()==working and index(attached).read_bytes()==before
    assert index(detached).read_bytes()==sibling and (repo/".git/index").read_bytes()==primary_index
    assert (repo/".git/HEAD").read_bytes()==primary and not index(attached).with_name("index.lock").exists()
    print("PASS original index recovered and both working edits preserved")
    print("PASS primary and detached indexes unchanged")

    def verify(a,b,c,work,code):
        packet = len(p).to_bytes(2,"big")+p+work+a[7:47]+b[7:47]+a+b+c
        result = subprocess.run([here.parent/"linkededit/candidate"],input=packet,capture_output=True)
        assert (result.returncode,result.stdout)==(code,b"")

    verify(start,middle,end,os.fsencode(source.relative_to(attached)),0)
    verify(start,middle,middle,p,2)
    verify(start,start,end,p,2)
    verify(start,middle,end,p[:-1]+b"x",2)
    verify(start,middle,end[:-2]+b"x\0",p,2)
    print("PASS stale restore, unchanged add and crossed paths refused")
