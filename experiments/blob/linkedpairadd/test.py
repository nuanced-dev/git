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




flags = ["--literal-pathspecs","add","--"]
os.environ["GIT_OPTIONAL_LOCKS"] = "0"

def run(root,paths,status=0):
    r = subprocess.run([sys.executable,"-B",here/"cli.py",*flags,*paths],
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
    print("SOURCE two Git worktrees at adjacent public experiments snapshots")

    import cli
    site,rust = "site/build.mjs","blob/recursivetree/main.rs"
    paths = (site,rust)
    git("read-tree","HEAD")
    for checkout in (attached,detached):
        git("-C",checkout,"read-tree","HEAD")
    git("-C",attached,"checkout-index","-u","--",*paths)
    admin = repo/".git/worktrees/review"
    index,lock = admin/"index",admin/"index.lock"
    siblings = [repo/".git/index",repo/".git/worktrees/prior/index"]
    preserved = [p.read_bytes() for p in siblings]
    files = [attached/name for name in paths]
    original = [file.read_bytes() for file in files]
    edited = [data+b"\n// paired edit\n" for data in original]
    for file,data in zip(files,edited):
        file.write_bytes(data)
    before = index.read_bytes()
    lock.write_bytes(b"held")
    run(attached,paths,128)
    assert lock.read_bytes()==b"held" and index.read_bytes()==before
    lock.unlink()
    files[0].unlink()
    run(attached,(rust,site),128)
    assert index.read_bytes()==before and not lock.exists()
    files[0].write_bytes(edited[0])
    run(attached,(rust,rust),128)
    assert index.read_bytes()==before and not lock.exists()
    print("PASS held lock, missing second file and duplicate leave index unchanged")
    p,q = rust.encode(),site.encode()
    i,j = b"a"*20,b"b"*20
    old = [(p,j),(q,i)]
    mid = [(p,i),(q,i)]
    newrows = [(p,i),(q,j)]
    for middle,final,code in [(mid,newrows,0),(old,newrows,2),(mid,mid,2),(mid,old,2)]:
        packet = cli.packet(p,i,q,j,old,middle,final)
        r = subprocess.run([here/"candidate"],input=packet,capture_output=True)
        assert (r.returncode,r.stdout)==(code,b"")
    print("PASS broken intermediate and wrong final records refused")
    alt = Path(tmp)/"alternate"
    alt.write_bytes(before)
    def oracle(*args):
        return subprocess.run(["/git/git",*args],cwd=attached,capture_output=True,check=True,
                              env=dict(os.environ,GIT_INDEX_FILE=str(alt))).stdout

    def status(label,xy):
        args = ["--literal-pathspecs","status","--porcelain=v1","-z","--untracked-files=no","--",*paths]
        expected = b"".join(xy+b" "+name+b"\0" for name in (p,q)) if xy else b""
        actual = subprocess.check_output([sys.executable,"-B",here.parent/"linkedpairstatus/cli.py",*args],
                                        cwd=attached,env=isolated)
        assert actual==oracle(*args)==expected
        print("STATUS",label,repr(actual))
    status("working",b" M")
    for label,contents,order in (("edit",edited,paths),("restore",original,paths[::-1])):
        if label=="restore":
            for file,data in zip(files,contents):
                file.write_bytes(data)
        assert run(attached,order)==b""
        for name,file,data in zip(paths,files,contents):
            assert git("-C",attached,"show",":"+name)==data==file.read_bytes()
        oracle(*flags,*order)
        listing = oracle("ls-files","-sz")
        assert listing==git("-C",attached,"ls-files","-sz")
        names = [r[50:] for r in listing.split(b"\0")[:-1]]
        end = 12+sum((62+len(name)+8)//8*8 for name in names)
        assert len(names)==2349 and index.read_bytes()[:-20]==alt.read_bytes()[:end]
        assert not lock.exists() and preserved==[f.read_bytes() for f in siblings]
        print("MATCH",label,len(names),"complete records",sum(map(len,contents)),"staged bytes")
        status(label,b"M " if label=="edit" else b"")
    assert (repo/".git/HEAD").read_bytes()==primary
    print("PASS primary and sibling indexes preserved, both files restored")
