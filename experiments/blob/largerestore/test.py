"""Stage the actual decoder package and replace one file in disposable repositories."""
import zlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import restore
from ancestorpath import cli
reader = Path(cli.__file__).resolve()
creator = reader.parent.parent/"stagedbranch/publish.py"
driver = creator.parent.parent/"largeadd/add.py"
tree = "411c67b884274da4d2c5e27aa34fe3b852918eab:blob/trees"
for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]
os.environ.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null",
                  GIT_INDEX_VERSION="2", GIT_EXEC_PATH="/git")
isolated = dict(os.environ, PATH="/nonexistent")
del isolated["GIT_EXEC_PATH"]


def git(where, *args):
    return subprocess.run(["/git/git",*args],cwd=where,check=True,
                          capture_output=True,timeout=30).stdout


def invoke(path, status):
    result = subprocess.run([sys.executable,"-B",driver,"add","--",path],
                            cwd=repo,capture_output=True,env=isolated,timeout=60)
    assert result.returncode==status and not result.stdout,(path,result.stderr)


def stage(path, data):
    for folder in (repo,oracle):
        file = folder/path
        file.parent.mkdir(parents=True,exist_ok=True)
        file.write_bytes(data)
        file.chmod(0o644)
    git(oracle,"add","--",path)
    invoke(path,0)
    listing = git(repo,"ls-files","-s","-z")
    assert listing==git(oracle,"ls-files","-s","-z")
    assert git(repo,"cat-file","blob",":"+path)==data
    return listing.split(b"\0")[:-1]



for role in ("AUTHOR","COMMITTER"):
    for key,value in (("NAME","Test"),("EMAIL","test@example.org"),("DATE","1117148400 +0000")):
        os.environ[f"GIT_{role}_{key}"] = value


def run(args,status=0):
    before = (repo/".git/index").read_bytes()
    head = (repo/".git/HEAD").read_bytes()
    refs = git(repo,"for-each-ref")
    result = subprocess.run([sys.executable,"-B",creator,*args],cwd=repo,
                            capture_output=True,env=isolated,timeout=90)
    assert result.returncode==status,(status,result.stderr)
    assert before==(repo/".git/index").read_bytes()
    assert head==(repo/".git/HEAD").read_bytes()
    if status:
        assert not result.stdout and refs==git(repo,"for-each-ref")
    return result.stdout


def query(path,content=True,status=0,compare=True,rev='HEAD'):
    args = ["cat-file","blob"] if content else ["rev-parse","--verify"]
    args.append(rev+":"+path)
    result = subprocess.run([sys.executable,"-B",reader,*args],cwd=repo,env=isolated,
                            capture_output=True,timeout=60)
    assert result.returncode==status and (not status or not result.stdout),args
    if compare:
        reference = subprocess.run(["/git/git",*args],cwd=repo,capture_output=True)
        assert (result.returncode,result.stdout)==(reference.returncode,reference.stdout),args
    return result.stdout


def stale(root):
    head,line,branch = cli.snapshot(repo/".git")
    data = cli.packet(repo/".git/objects",head,line,branch)
    start = 2+len(head)
    end = start+len(branch)
    for bad in (data[:start]+b"else"+data[end:],
                data[:end]+root.encode()+data[end+40:],
                data[:-1]):
        result=subprocess.run([reader.parent/"candidate"],input=bad,capture_output=True)
        assert result.returncode==2 and not result.stdout
    print("PASS branch mismatch, stale tip and truncated commit refused")


def commit(label,msg,parent=None):
    actual = run(["main","-m",msg])
    git(oracle,"commit","-q","-m",msg)
    treeid = git(oracle,"rev-parse","HEAD^{tree}").strip().decode()
    assert actual==git(oracle,"rev-parse","HEAD")==git(repo,"rev-parse","HEAD")
    assert git(repo,"symbolic-ref","HEAD")==b"refs/heads/main\n"
    assert git(repo,"cat-file","blob","HEAD:src/lib.rt")==(repo/"src/lib.rt").read_bytes()
    oid=actual.strip().decode()
    body=git(repo,"cat-file","commit",oid)
    assert body==git(oracle,"cat-file","commit",oid)
    assert body.startswith(b"tree "+treeid.encode()+b"\n")
    assert git(repo,"rev-list","--parents","-1",oid).decode().split()==[oid]+([parent] if parent else [])
    assert git(repo,"ls-tree","-rtz",oid)==git(oracle,"ls-tree","-rtz",oid)
    for path in ("src/lib.rt","BUILD.bazel","proofs/Lib.antt"):
        assert query(path)==(repo/path).read_bytes()
        obj = query(path,False).strip().decode()
        if path=="src/lib.rt":
            print(label,"HEAD:src/lib.rt",obj,len((repo/path).read_bytes()),"bytes")
    query("src",False)
    for depth in range({"Original":1,"Edited":2,"Restored":3}[label]):
        rev = "HEAD~"+str(depth)
        content = query("src/lib.rt",rev=rev)
        ident = query("src/lib.rt",False,rev=rev).strip().decode()
        print(label,rev+":src/lib.rt",ident,len(content),"bytes")
    beyond = "HEAD~"+str(depth+1)
    query("src/lib.rt",status=128,rev=beyond)
    query("src/lib.rt",False,status=128,rev=beyond)
    print(label,"tree",treeid)
    print(label,"commit",oid)
    return oid


def challenge(root,child):
    parent=root.encode()
    current=parent+b"\n"
    proposed=child.encode()+b"\n"
    treeid=git(repo,"rev-parse","HEAD^{tree}")
    body=git(repo,"cat-file","commit",child)
    head=b"ref: refs/heads/main\n"
    def check(want, new=proposed, tree=treeid, branch=b"main", old=current, data=body):
        flags=bytes([1,1,2,len(head),len(branch),len(old)])
        packet=flags+new+tree+parent+head+branch+old+data
        r=subprocess.run([creator.parent/"candidate"],input=packet,capture_output=True)
        assert (r.returncode,r.stdout)==((0,proposed) if want else (2,b""))
    check(True)
    check(False,new=proposed[:-1]+b"!")
    check(False,tree=treeid[:-1]+b"!")
    check(False,tree=git(repo,"rev-parse","HEAD~1^{tree}"))
    check(False,branch=b"else")
    check(False,old=proposed)
    check(False,data=git(repo,"cat-file","commit",root))
    print("PASS six invalid branch decisions refused")


with tempfile.TemporaryDirectory() as tmp:
    source,repo,oracle = (Path(tmp)/x for x in ("source","candidate","oracle"))
    for directory in (source,repo,oracle):
        directory.mkdir()
        git(directory,"init","-q","--template=","--object-format=sha1","-b","main")
    subprocess.run(["/git/git","unpack-objects","-q"],cwd=source,
                   stdin=sys.stdin.buffer,check=True)
    paths = git(source,"ls-tree","-rz","--name-only",tree).split(b"\0")[:-1]
    assert len(paths)==14
    for name in reversed(paths):
        path = name.decode()
        data = git(source,"cat-file","blob",tree+"/"+path)
        before = stage(path,data)
        print("STAGE",path,len(data))
    query("src/lib.rt",status=128)
    root = commit("Original","Import tree decoder")
    initial = git(source,"rev-parse",tree).strip().decode()
    assert git(repo,"rev-parse",root+"^{tree}").strip().decode()==initial
    print("PASS all 14 staged entries match Git")
    run(["other","-m","wrong branch"],2)
    head=repo/".git/HEAD"
    symbolic=head.read_bytes()
    head.write_bytes(root.encode()+b"\n")
    query("src/lib.rt",status=128,compare=False)
    run(["main","-m","detached"],2)
    head.write_bytes(symbolic)
    run(["main","-m","x"*9999],2)
    print("PASS wrong branch, detached HEAD and oversized body refused")
    path = "src/lib.rt"
    original = (repo/path).read_bytes()
    assert len(original)==11268
    edit = original+b"\n// local edit\n"
    print("candidate add -- src/lib.rt")
    after = stage(path,edit)
    (repo/path).write_bytes(b"unstaged")
    assert query(path)==original and git(repo,"cat-file","blob",":"+path)==edit
    print("PASS HEAD returned original bytes despite staged and unstaged edits")
    (repo/path).write_bytes(edit)
    query("missing",status=128)
    query("missing",False,128)
    query("src",status=128,compare=False)
    print("PASS unborn, missing, directory blob and detached requests refused")
    diff = set(after)-set(before)
    assert len(diff)==1 and len(after)==len(before)
    print(next(iter(diff)).decode())
    objects = repo/".git/objects"
    oid = git(repo,"rev-parse",":"+path).strip().decode()
    target = objects/oid[:2]/oid[2:]
    saved = target.read_bytes()
    target.unlink()
    prior = set(objects.rglob("*"))
    run(["main","-m","broken"],2)
    raw = zlib.decompress(saved)
    for bad in (saved[:-1],zlib.compress(raw[:-1]+b"!")):
        target.write_bytes(bad)
        run(["main","-m","broken"],2)
        target.unlink()
    assert prior==set(objects.rglob("*"))
    target.write_bytes(saved)
    print("PASS missing, truncated and edited blobs stopped tree publication")
    lock=repo/".git/refs/heads/main.lock"
    lock.write_bytes(b"held")
    run(["main","-m","Document the decoder"],2)
    assert lock.read_bytes()==b"held" and git(repo,"rev-parse","HEAD").strip().decode()==root
    lock.unlink()
    print("PASS competing lock preserved the original tip")
    child = commit("Edited","Document the decoder\n",root)
    stale(root)
    challenge(root,child)
    args=["diff-tree","--no-commit-id","--name-status","-r",root,child]
    diff=git(repo,*args)
    assert diff==git(oracle,*args)==b"M\tsrc/lib.rt\n"
    assert git(repo,"cat-file","blob",child+":"+path)==edit
    print("PASS commit IDs, bodies and sole parent match Git")
    print("PASS diff-tree reports only M src/lib.rt")
    assert stage(path,original)==before
    restored = commit("Restored","Restore decoder",child)
    assert git(repo,"rev-parse",restored+"^{tree}").strip().decode()==initial
    assert git(repo,"rev-list",restored).decode().splitlines()==[restored,child,root]
    objects=repo/".git/objects"
    state=cli.snapshot(repo/".git")
    zero=cli.packet(objects,*state,0)
    two=cli.packet(objects,*state,2)
    pos=2+len(state[0])+len(state[2])+41
    def selected_end(data):
        return pos+164+int.from_bytes(data[pos+41:pos+43],"big")
    # The restored tip and original commit have identical trees but distinct IDs.
    swapped=two[:pos+41]+zero[pos+41:selected_end(zero)]+two[selected_end(two):]
    for data,status in [(two,0),(swapped,2),(two[:pos]+bytes([1])+two[pos+1:],2)]:
        r=subprocess.run([reader.parent/"candidate"],input=data,capture_output=True)
        assert r.returncode==status and r.stdout==(b"" if status else initial.encode())
    print("PASS same-tree commit substitution and wrong depth refused")
    middle=objects/child[:2]/child[2:]
    saved=middle.read_bytes()
    middle.unlink()
    query("src/lib.rt",status=128,compare=False,rev="HEAD~2")
    raw=zlib.decompress(saved)
    middle.write_bytes(zlib.compress(raw[:-1]+b"!"))
    query("src/lib.rt",status=128,compare=False,rev="HEAD~2")
    middle.write_bytes(saved)
    assert query("src/lib.rt",rev="HEAD~2")==original
    assert query("src/lib.rt",rev="HEAD~1")==edit
    print("PASS missing and altered intermediate commits refused")
    print("PASS 12 ancestor lookups and six beyond-root refusals match Git")
    git(repo,"fsck","--strict","--no-dangling",restored)
    print("PASS 21 HEAD path comparisons across three commits")
    print("PASS three commits, original tree restored, strict fsck")
    print("PASS index and symbolic HEAD preserved across three branch updates")

    index = repo/".git/index"
    lock = repo/".git/index.lock"
    (repo/path).write_bytes(b"uncommitted work\n")
    def recover(depth, expected=None, file=path):
        args=["--literal-pathspecs","restore","--source=HEAD~"+str(depth),"--staged","--",file]
        old=index.read_bytes()
        r=subprocess.run([sys.executable,"-B",Path(restore.__file__).resolve(),*args],
                         cwd=repo,env=isolated,capture_output=True,timeout=60)
        assert not r.stdout and git(repo,"rev-parse","HEAD").strip().decode()==restored
        assert (repo/path).read_bytes()==b"uncommitted work\n"
        if expected is None:
            assert r.returncode==128 and index.read_bytes()==old,(args,r.stderr)
            return
        assert r.returncode==0,r.stderr
        assert git(oracle,*args)==r.stdout
        assert git(repo,"ls-files","-sz")==git(oracle,"ls-files","-sz")
        assert git(repo,"cat-file","blob",":"+file)==expected
        tree_id=git(repo,"write-tree")
        assert tree_id==git(oracle,"write-tree")
        print("HEAD~"+str(depth),file,len(expected),"bytes staged",tree_id.strip().decode())
    lock.write_bytes(b"held")
    recover(1)
    assert lock.read_bytes()==b"held"
    lock.unlink()
    recover(3)
    recover(1,file="missing")
    recover(1,file="src")
    prior=target.read_bytes()
    target.unlink()
    recover(1)
    target.write_bytes(zlib.compress(zlib.decompress(prior)[:-1]+b"!"))
    recover(1)
    target.write_bytes(prior)
    assert not lock.exists()
    print("PASS lock, absent history, missing file, directory and two damaged blob cases preserved index")
    recover(1,edit)
    recover(1,edit)
    recover(2,original)
    recover(0,(repo/"BUILD.bazel").read_bytes(),"BUILD.bazel")
    print("PASS four staged listings and trees match Git")
    print("PASS working edit and HEAD preserved")
