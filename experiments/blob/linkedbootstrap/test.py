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




def populate(root,path,status=0):
    r = subprocess.run([sys.executable,"-B",here.parent/"linkedpopulate/cli.py","checkout-index","-z","--stdin"],input=path,
                       cwd=root,env=isolated,capture_output=True,timeout=240)
    assert r.returncode==status,r.stderr
    if status:
        assert not r.stdout
    return r.stdout


def manifest(files):
    return bytes([len(files)])+b"".join(
        len(p).to_bytes(2,"big")+len(b).to_bytes(4,"big")+p+b for p,b in files)


def files(root):
    return sorted((os.fsencode(f.relative_to(root)),f.read_bytes())
                  for f in root.rglob("*") if f.is_file())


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
    detached = Path(tmp)/"prior"
    git("worktree","add","--no-checkout","-b","verified-git",attached,"HEAD")
    git("worktree","add","--no-checkout","--detach",detached,"HEAD~1")
    git("read-tree","HEAD")
    primary_index = (repo/".git/index").read_bytes()
    print("SOURCE attached tip and detached parent in two linked worktrees")

    def index(root):
        return repo/".git/worktrees"/root.name/"index"

    git("-C",detached,"read-tree","HEAD")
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
    assert populate(attached,names)==b""
    assert index(attached).read_bytes()==before and index(detached).read_bytes()==sibling
    print("PASS checked read-tree, ls-files and checkout-index with Git off PATH")
    decoder = "blob/trees/src/lib.rt"
    p = decoder.encode()
    assert p in names.split(b"\0")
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
    initial_rows = checked("linkedstage","ls-files","-sz")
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
    heads = [admin/"HEAD",base/"worktrees/prior/HEAD",base/"HEAD"]
    saved = [p.read_bytes() for p in heads]
    msg = b"Stage the linked decoder"
    other = git("rev-parse","HEAD~1").strip()
    branch = b"verified-git"
    ref = base/"refs/heads/verified-git"
    lock = ref.with_suffix(".lock")
    def run(parent,code,checkout=attached,name=branch):
        r = subprocess.run([sys.executable,"-B",here.parent/"linkedadvance/cli.py",name,parent,"-m",msg],cwd=checkout,
                           capture_output=True,env=isolated,timeout=900)
        assert r.returncode==code,r.stderr
        if code:
            assert not r.stdout
        return r.stdout

    run(other,2)
    run(tip,2,name=b"main")
    run(other,2,checkout=detached)
    lock.write_bytes(b"held")
    run(tip,2)
    assert lock.read_bytes()==b"held" and refs==git("show-ref")
    lock.unlink()
    print("PASS stale parent, wrong branch, detached HEAD and held lock refused")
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
    assert index(detached).read_bytes()==sibling and (repo/".git/index").read_bytes()==primary_index
    assert saved==[p.read_bytes() for p in heads] and not lock.exists()
    assert git("show-ref")==refs.replace(tip+b" refs/heads/verified-git",child+b" refs/heads/verified-git")
    assert git("-C",attached,"show","HEAD:"+decoder)==staged
    assert git("-C",detached,"rev-parse","HEAD").strip()==other
    assert git("rev-parse","HEAD").strip()==tip
    print("PASS strict fsck, main, detached HEAD, three indexes and working edit preserved")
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

    replica = Path(tmp)/"replica"
    git("worktree","add","--no-checkout","--detach",replica,child)
    assert not index(replica).exists() and not (replica/"blob").exists()

    def fresh(package,*args):
        return subprocess.check_output([sys.executable,"-B",here.parent/package/"cli.py",*args],
                                       cwd=replica,env=isolated,timeout=300)

    assert fresh("linkedread","read-tree","HEAD~0")==b""
    snapshot = index(replica).read_bytes()
    requests = select(replica,"blob/trees")
    assert requests==names and populate(replica,requests)==b""
    listing = fresh("linkedstage","ls-files","-sz")
    newrow, = [r+b"\0" for r in listing.split(b"\0") if r[50:]==p]
    copied = (replica/decoder).read_bytes()
    print("REPLICA fresh detached checkout from",child.decode())
    assert listing==oracle("ls-files","-sz") and newrow==middle
    assert requests==oracle("ls-files","-z","--","blob/trees")
    package = {os.fsencode(f.relative_to(replica)):f.read_bytes()
               for f in (replica/"blob").rglob("*") if f.is_file()}
    reference_files = {name:oracle("show",child+b":"+name)
                       for name in requests.split(b"\0")[:-1]}
    assert package==reference_files and len(package)==14
    print("MATCH replica",len(package),"files",sum(map(len,package.values())),"bytes and 2349 entries")
    args = ["--literal-pathspecs","status","--porcelain=v1","-z","--untracked-files=no","--",decoder]
    assert fresh("linkedstatus",*args)==git("-C",replica,*args)==b""
    assert fresh("linkedpath","show","HEAD:"+decoder)==copied==staged
    print("PASS replica decoder clean with",len(copied),"bytes")

    def compare(row,data,later,code):
        fields = [p,middle[7:47],middle,row,staged,committed,data,later]
        packet = b"".join(len(x).to_bytes(4,"big")+x for x in fields)
        result = subprocess.run([here.parent/"linkedrecheckout/candidate"],input=packet,capture_output=True)
        assert (result.returncode,result.stdout)==(code,b"")

    compare(newrow,copied,source.read_bytes(),0)
    compare(start,copied,working,2)
    compare(newrow[:-2]+b"x\0",copied,working,2)
    compare(newrow,copied[:-1]+b"!",working,2)
    compare(newrow,working,working+b"!",2)
    compare(newrow,copied,copied,2)
    print("PASS stale ID, crossed path, modified copy and working leakage refused")
    assert source.read_bytes()==working and index(replica).read_bytes()==snapshot
    assert index(attached).read_bytes()==frozen and index(detached).read_bytes()==sibling
    assert (repo/".git/index").read_bytes()==primary_index
    status("original",b" M")
    print("PASS four indexes preserved and second edit isolated")

    def package_rows(data):
        return [(r[7:47],r+b"\0") for r in data.split(b"\0")[:-1]
                if r[50:].startswith(b"blob/trees/")]

    prior_rows = package_rows(initial_rows)
    rows = package_rows(listing)
    assert len(rows)==len(prior_rows)==14
    sources = sorted(package.items())
    ys = [(name,b"\0") for name in requests.split(b"\0")[:-1]]
    def verify(xs,ys,zs,want,records=None,prior=None):
        groups = (xs,ys,zs,rows if records is None else records,
                  prior_rows if prior is None else prior)
        r = subprocess.run([here/"candidate"],input=b"".join(map(manifest,groups)),capture_output=True)
        assert (r.returncode,r.stdout)==(want,b""),r.stderr

    root = git("rev-parse",child+b":blob/trees").strip()
    path = "src/lib.rt"
    workspace = Path("/rt/rattle")
    with tempfile.TemporaryDirectory(prefix="gen_",dir=workspace) as folder:
        package = Path(folder)
        shutil.copytree(replica/"blob/trees",package,dirs_exist_ok=True)
        verify(sources,ys,files(package),0)
        print("PASS 14 original stage rows match the child checkout and build inputs")
        verify(sources,ys,files(package),2,prior=prior_rows[::-1])
        verify(sources,ys,files(package),2,prior=prior_rows[:-1])
        stale = [(start[7:47],start) if r==middle else (h,r) for h,r in prior_rows]
        verify(sources,ys,files(package),2,prior=stale)
        h,r = prior_rows[-1]
        verify(sources,ys,files(package),2,prior=prior_rows[:-1]+[(h,r[:-1]+b"!")])
        print("PASS stale, changed, reordered and missing original records refused")
        assert (package/path).read_bytes()==edit==copied

        verify(sources,ys,files(package),2,rows[::-1])
        verify(sources,ys,files(package),2,rows[:-1])
        print("PASS reordered and incomplete index rows refused")
        wrong = [(p.replace(b"blob/trees/",b"blob/treef/"),b) for p,b in sources]
        verify(wrong,[(p,b"\0") for p,b in wrong],files(package),2)
        print("PASS crossed package prefix refused")
        code = package/path
        code.write_bytes(edit[:-1]+b"!")
        verify(sources,ys,files(package),2)
        code.write_bytes(edit)
        verify(sources,ys,files(package)[:-1],2)
        verify(sources,ys[:-1],files(package),2)
        print("PASS changed source, missing build file and incomplete request refused")
        verify(sources,ys,files(package),0)
        print("PASS exact staged package before build")
        targets = ("reader","candidate")
        subprocess.run(["bash","/tmp/build.sh",*[f"//{package.name}:{t}" for t in targets]],
                       cwd=workspace,check=True)
        verify(sources,ys,files(package),0)
        print("PASS exact staged package after build")
        output = workspace/"bazel-bin"/package.name
        replay = repo/"replay"
        shutil.copytree(package,replay)
        verify(sources,ys,files(replay),0)
        for t in targets:
            shutil.copy2(output/t,replay/t)
            subprocess.run(["cmp",replay/t,output/(t+".verdict")],check=True)
            subprocess.run(["sha256sum",output/t,output/(t+".verdict")],check=True)
        print("PASS rebuilt reader and writer match their verdicts")
        ids = [root]
        ids.extend(line.split()[2] for line in git("ls-tree","-rd",root).splitlines())
        assert len(ids)==4
        for oid in ids:
            body = git("cat-file","tree",oid)
            records = subprocess.check_output([replay/"reader"],input=body)
            expected = bytearray()
            for row in git("ls-tree","-z",oid).split(b"\0")[:-1]:
                meta,name = row.split(b"\t",1)
                mode,kind,ident = meta.split()
                expected.extend(bytes([kind==b"tree",len(name)])+name+bytes.fromhex(ident.decode()))
            assert records==expected
            assert subprocess.check_output([replay/"candidate"],input=records)==body
            print("TREE",oid.decode(),len(body),"bytes")
        print("PASS four package trees decoded and re-encoded exactly")
        for suite in ("test.py","codec.py"):
            subprocess.run([sys.executable,"-Bu",suite],cwd=replay,check=True)
        print("PASS both recovered suites")
    assert files(replica/"blob/trees")==[(p[11:],v) for p,v in sources]
    assert source.read_bytes()==working and index(replica).read_bytes()==snapshot
    assert index(attached).read_bytes()==frozen and index(detached).read_bytes()==sibling
    assert (repo/".git/index").read_bytes()==primary_index
    print("PASS checkout, four indexes and later working edit unchanged after rebuild")
