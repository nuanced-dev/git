import shutil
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




with tempfile.TemporaryDirectory() as tmp:
    repo = Path(tmp)/"repo"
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
    attached = Path(tmp)/"review"
    git("read-tree","HEAD")
    primary_index = (repo/".git/index").read_bytes()
    print("SOURCE primary main at",tip.decode())
    def index(root):
        return repo/".git/worktrees"/root.name/"index"

    subprocess.run([sys.executable,"-B",here.parent/"linkedfull/cli.py","worktree","add","-b",
                    "verified-git","review","HEAD"],cwd=repo,env=isolated,check=True,timeout=1800)
    initial = subprocess.check_output([sys.executable,"-B",here.parent/"linkedtree/cli.py","rev-parse",
                                       "--verify","HEAD^{tree}"],cwd=attached,env=isolated)
    assert initial==new.encode()+b"\n"
    print("PASS created branch and populated worktree with Git off PATH")
    decoder = "blob/trees/src/lib.rt"
    p = decoder.encode()
    source = attached/decoder
    original = source.read_bytes()
    alternate = Path(tmp)/"oracle-index"

    objects = Path(tmp)/"oracle-objects"
    shutil.copytree(repo/".git/objects",objects)
    def oracle(*args):
        return subprocess.check_output(["/git/git",*args],cwd=attached,
                                       env=dict(os.environ,GIT_INDEX_FILE=str(alternate),GIT_OBJECT_DIRECTORY=str(objects)))

    def checked(package,*args):
        return subprocess.check_output([sys.executable,"-B",here.parent/package/"cli.py",*args],
                                       cwd=attached,env=isolated,timeout=240)

    oracle("read-tree","HEAD")
    assert original==oracle("show","HEAD:"+decoder)
    expected = Path(tmp)/"expected"
    oracle("checkout-index","-a","--prefix="+str(expected)+"/")
    def contents(directory):
        return {str(f.relative_to(directory)):(f.stat().st_mode & 0o777,f.read_bytes())
                for f in directory.rglob("*") if f.is_file() and f!=directory/".git"}
    baseline = contents(expected)
    assert contents(attached)==baseline and len(baseline)==2349
    print("MATCH 2349 working files and modes before editing")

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
    staged = checked("linkedshow","show",":"+decoder)
    assert staged==edit and staged!=working
    admin = index(attached).parent
    frozen = index(attached).read_bytes()
    print("SOURCE decoder HEAD, staged and working bytes",len(original),len(staged),len(working))
    base = repo/".git"
    refs = git("show-ref")
    heads = [admin/"HEAD",base/"HEAD"]
    saved = [p.read_bytes() for p in heads]
    msg = b"Stage the linked decoder"
    other = git("rev-parse","HEAD~1").strip()
    branch = b"verified-git"
    ref = base/"refs/heads/verified-git"
    lock = ref.with_suffix(".lock")
    def run(parent,code,checkout=attached,name=branch):
        r = subprocess.run([sys.executable,"-B",here/"cli.py",name,parent,"-m",msg,initial[:-1]],cwd=checkout,
                           capture_output=True,env=isolated,timeout=900)
        assert r.returncode==code,r.stderr
        if code:
            assert not r.stdout
        return r.stdout

    run(other,2)
    run(tip,2,name=b"main")
    lock.write_bytes(b"held")
    run(tip,2)
    assert lock.read_bytes()==b"held" and refs==git("show-ref")
    lock.unlink()
    print("PASS stale parent, wrong branch and held lock refused")
    assert not (base/"logs").exists() and not (admin/"logs").exists()
    print("BUILD linked tree and child from 2349 paths")
    output = run(tip,0)
    child = output.strip()
    body = git("cat-file","commit",child)
    tree = git("rev-parse",child+b"^{tree}").strip()
    assert tree.decode()!=new and git("show",child+b":"+decoder.encode())==staged
    assert body.startswith(b"tree "+tree+b"\nparent "+tip+b"\n")
    assert git("ls-tree","-r","-z",tree).count(b"\0")==2349
    print("READBACK",tree.decode(),len(staged),"decoder bytes before Git commit-tree")
    assert oracle("write-tree")==tree+b"\n"
    assert oracle("commit-tree",tree,"-p",tip,"-m",msg)==output
    assert oracle("cat-file","commit",child)==body
    assert git("diff-tree","-r","-z","--name-status",tip,child)==b"M\0"+decoder.encode()+b"\0"
    git("fsck","--strict","--no-dangling",child)
    print("PARENT",tip.decode())
    print("CHILD",child.decode())
    print("MATCH",len(body),"commit bytes, 2349 paths and one decoder edit")
    assert source.read_bytes()==working and index(attached).read_bytes()==frozen
    assert (repo/".git/index").read_bytes()==primary_index
    assert saved==[p.read_bytes() for p in heads] and not lock.exists()
    assert git("show-ref")==refs.replace(tip+b" refs/heads/verified-git",child+b" refs/heads/verified-git")
    assert git("-C",attached,"show","HEAD:"+decoder)==staged
    assert git("rev-parse","HEAD").strip()==tip
    print("PASS strict fsck, main, both indexes and working edit preserved")
    check = Path(tmp)/"oracle.git"
    git("init","--bare","-q","--template=","--object-format=sha1",check)
    def reference(*args):
        return subprocess.run(["/git/git","--git-dir",check,*args],check=True,capture_output=True,
                              env=dict(os.environ,GIT_OBJECT_DIRECTORY=str(objects))).stdout
    reference("update-ref","refs/heads/verified-git",tip)
    reference("update-ref","refs/heads/verified-git",child,tip)
    assert (check/"refs/heads/verified-git").read_bytes()==ref.read_bytes()==output
    print("MATCH Git update-ref in separate repository and linked HEAD readback")
    committed = checked("linkedpath","show","HEAD:"+decoder)
    assert committed==staged and source.read_bytes()==working
    assert stage("commit",staged)==middle
    status("commit",b" M")
    print("MATCH committed",len(committed),"bytes and working",len(working),"bytes")

    def verify(row,body,current,code):
        fields = [p,start[7:47],middle[7:47],start,row,staged,body,current]
        packet = b"".join(len(x).to_bytes(4,"big")+x for x in fields)
        result = subprocess.run([here.parent/"linkedcycle/candidate"],input=packet,capture_output=True)
        assert (result.returncode,result.stdout)==(code,b"")

    verify(middle,committed,source.read_bytes(),0)
    verify(middle,working,working+b"!",2)
    verify(middle,committed,staged,2)
    verify(start,committed,working,2)
    verify(middle[:-2]+b"x\0",committed,working,2)
    print("PASS wrong body, missing divergence, stale row and wrong path refused")
    assert index(attached).read_bytes()==frozen and (repo/".git/HEAD").read_bytes()==primary

    baseline[decoder] = (baseline[decoder][0],working)
    assert contents(attached)==baseline
    import cli
    name = cli.kernel(b"\0"+tip)
    raw = cli.load(base/"objects",name)
    digest = cli.hashlib.sha1(raw).hexdigest().encode()
    fields = [tip+b"\n",name,digest,initial,tree+b"\n",tip,raw]
    assert subprocess.check_output([here/"candidate"],input=b"".join(fields))==body
    for i,value in ((3,old.encode()+b"\n"),(5,other),(0,other+b"\n"),(2,b"0"*40)):
        bad = fields.copy()
        bad[i] = value
        result = subprocess.run([here/"candidate"],input=b"".join(bad),capture_output=True)
        assert (result.returncode,result.stdout)==(2,b"")
    print("PASS crossed root, parent, revision and digest refused")
    print("PASS 2348 other files unchanged")
