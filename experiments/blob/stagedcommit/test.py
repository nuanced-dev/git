"""Stage the actual decoder package and replace one file in disposable repositories."""
import zlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile

creator = Path("create.py").resolve()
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
    result = subprocess.run([sys.executable,"-B",creator,*args],cwd=repo,
                            capture_output=True,env=isolated,timeout=90)
    assert result.returncode==status,(status,result.stderr)
    assert before==(repo/".git/index").read_bytes()
    assert head==(repo/".git/HEAD").read_bytes() and not git(repo,"for-each-ref")
    if status:
        assert not result.stdout
    return result.stdout


def commit(label,msg,parent=None):
    args = (["-p",parent] if parent else [])+["-m",msg]
    actual = run(args)
    treeid = git(oracle,"write-tree").strip().decode()
    assert actual==git(oracle,"commit-tree",treeid,*args)
    oid=actual.strip().decode()
    body=git(repo,"cat-file","commit",oid)
    assert body==git(oracle,"cat-file","commit",oid)
    assert body.startswith(b"tree "+treeid.encode()+b"\n")
    assert git(repo,"rev-list","--parents","-1",oid).decode().split()==[oid]+([parent] if parent else [])
    assert git(repo,"ls-tree","-rtz",oid)==git(oracle,"ls-tree","-rtz",oid)
    print(label,"tree",treeid)
    print(label,"commit",oid)
    return oid


for invalid in [b"a"*40+b"\r",b"G"*40+b"\n",b"0"*39+b"\n",b"a"*40+b"\0"]:
    bad=subprocess.run([creator.parent/"candidate"],input=b"\0"+invalid,capture_output=True)
    assert bad.returncode==2 and not bad.stdout
print("PASS four malformed tree lines refused")


with tempfile.TemporaryDirectory() as tmp:
    source,repo,oracle = (Path(tmp)/x for x in ("source","candidate","oracle"))
    for directory in (source,repo,oracle):
        directory.mkdir()
        git(directory,"init","-q","--template=","--object-format=sha1")
    subprocess.run(["/git/git","unpack-objects","-q"],cwd=source,
                   stdin=sys.stdin.buffer,check=True)
    paths = git(source,"ls-tree","-rz","--name-only",tree).split(b"\0")[:-1]
    assert len(paths)==14
    for name in reversed(paths):
        path = name.decode()
        data = git(source,"cat-file","blob",tree+"/"+path)
        before = stage(path,data)
        print("STAGE",path,len(data))
    root = commit("Original","Import tree decoder")
    initial = git(source,"rev-parse",tree).strip().decode()
    assert git(repo,"rev-parse",root+"^{tree}").strip().decode()==initial
    print("PASS all 14 staged entries match Git")
    run(["-p",initial,"-m","tree as parent"],2)
    run(["-p","f"*40,"-m","missing"],2)
    run(["-m","x"*9999],2)
    print("PASS tree parent, missing parent and oversized body refused")
    path = "src/lib.rt"
    original = (repo/path).read_bytes()
    assert len(original)==11268
    edit = original+b"\n// local edit\n"
    print("candidate add -- src/lib.rt")
    after = stage(path,edit)
    diff = set(after)-set(before)
    assert len(diff)==1 and len(after)==len(before)
    print(next(iter(diff)).decode())
    objects = repo/".git/objects"
    oid = git(repo,"rev-parse",":"+path).strip().decode()
    target = objects/oid[:2]/oid[2:]
    saved = target.read_bytes()
    target.unlink()
    prior = set(objects.rglob("*"))
    run(["-p",root,"-m","broken"],2)
    raw = zlib.decompress(saved)
    for bad in (saved[:-1],zlib.compress(raw[:-1]+b"!")):
        target.write_bytes(bad)
        run(["-p",root,"-m","broken"],2)
        target.unlink()
    assert prior==set(objects.rglob("*"))
    target.write_bytes(saved)
    print("PASS missing, truncated and edited blobs stopped tree publication")
    child = commit("Edited","Document the decoder\n",root)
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
    git(repo,"fsck","--strict","--no-dangling",restored)
    print("PASS three commits, original tree restored, strict fsck")
    print("PASS index, HEAD and refs unchanged by commit creation")
