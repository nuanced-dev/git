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




def run(root,path,status=0):
    r = subprocess.run([sys.executable,"-B",here/"cli.py","show",":"+path],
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

    import cli
    for root in (attached,detached):
        git("-C",root,"read-tree","HEAD")
    path = "blob/trees/src/lib.rt"
    source = git("show","HEAD:"+path)
    target = attached/path
    target.parent.mkdir(parents=True)
    edited = source+b"\n// staged in review\n"
    target.write_bytes(edited)
    git("-C",attached,"add","--",path)
    working = edited+b"// working only\n"
    target.write_bytes(working)
    print("SOURCE decoder bytes",len(source),"staged",len(edited),"working",len(working))
    indexes = [index(attached),index(detached),repo/".git/index"]
    before = [i.read_bytes() for i in indexes]

    def compare(root,name,expected):
        actual = run(root,name)
        assert actual==git("-C",root,"show",":"+name)==expected
        print("MATCH",root.name,name,len(actual),"bytes")

    compare(attached,path,edited)
    compare(detached,path,source)
    compare(attached,"blob/trees/main.rs",git("show","HEAD:blob/trees/main.rs"))
    print("PASS staged edit wins over the working copy in review alone")
    missing = "blob/recursivetree/main.rs"
    compare(attached,missing,git("show","HEAD:"+missing))
    run(detached,missing,128)
    assert subprocess.run(["/git/git","show",":"+missing],cwd=detached,capture_output=True).returncode!=0
    print("PASS path added at the tip is absent in the detached parent")
    row = git("-C",attached,"ls-files","-sz","--",path)
    oid = row[7:47]
    for bad in (row[:-2]+b"x\0",row[:7]+b"0"*40+row[47:],row[:48]+b"1"+row[49:],row[:-1],row+row):
        try:
            cli.check(path.encode(),oid,bad)
        except subprocess.CalledProcessError as e:
            assert e.returncode==2
        else:
            raise AssertionError("invalid row accepted")
    print("PASS wrong name, ID, stage, missing NUL and duplicate row refused")
    name = oid.decode()
    obj = repo/".git/objects"/name[:2]/name[2:]
    saved = obj.with_suffix(".saved")
    obj.rename(saved)
    try:
        run(attached,path,128)
        import zlib
        obj.write_bytes(zlib.compress(b"blob 3\0bad"))
        run(attached,path,128)
    finally:
        saved.replace(obj)
    assert before==[i.read_bytes() for i in indexes] and target.read_bytes()==working
    assert (repo/".git/HEAD").read_bytes()==primary
    print("PASS missing and substituted blob refused without output")
    print("PASS three indexes and divergent working edit unchanged")
