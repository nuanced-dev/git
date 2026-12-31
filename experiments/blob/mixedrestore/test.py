import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zlib
import hashlib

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


import cli


def run(tool,*args,status=0):
    r = subprocess.run([sys.executable,"-B",here.parent/tool/"cli.py",*args],
                       cwd=repo,env=isolated,capture_output=True,timeout=240)
    assert r.returncode==status,r.stderr
    if status:
        assert not r.stdout
    return r.stdout


def oracle(*args):
    return subprocess.run(["/git/git",*args],cwd=repo,check=True,capture_output=True,
                          env=dict(os.environ,GIT_INDEX_FILE=str(reference))).stdout


def restore(selected,remaining,status=0):
    args = ["--literal-pathspecs","restore","--staged","--",*selected]
    before = index.read_bytes()
    assert run("mixedrestore",*args,status=status)==b""
    assert all((repo/p).read_bytes()==working[p] for p in paths)
    if status:
        assert index.read_bytes()==before
        return
    assert oracle(*args)==b""
    for p in paths:
        if p in additions and p not in remaining:
            assert git("ls-files","-z","--",p)==oracle("ls-files","-z","--",p)==b""
            continue
        expected = edits[p] if p in remaining else original[p]
        assert git("cat-file","blob",":"+p)==oracle("cat-file","blob",":"+p)==expected
    staged = git("ls-files","-sz")
    count = 2349+len(set(remaining)&set(additions))
    assert staged.count(b"\0")==count and staged==oracle("ls-files","-sz")
    assert run("bigstage","ls-files","-sz")==staged
    flags = ["diff","--cached","--no-renames","--name-status","-z","HEAD"]
    diff = run("bigcached",*flags)
    assert diff==oracle(*flags)==git(*flags)
    assert git("rev-parse","HEAD").strip()==tip
    # write-tree adds a TREE extension. Use disposable copies for both calls.
    saved = reference.read_bytes()
    expected = oracle("write-tree")
    reference.write_bytes(index.read_bytes())
    assert oracle("write-tree")==expected
    reference.write_bytes(saved)
    print("MATCH",count,"entries",len(staged),"staged bytes",len(diff),"diff bytes",expected.strip().decode())
    return diff


with tempfile.TemporaryDirectory() as tmp:
    repo = Path(tmp)
    git("init","-q","--template=","--object-format=sha1","-b","main")
    subprocess.run(["/git/git","unpack-objects","-q"],cwd=repo,
                   stdin=sys.stdin.buffer,check=True)
    old = "a63b22ed16404665f01c5fb49c7b5c1249312f4c"
    new = "d7e2f97d5415c4f43fcaa9e022a4cbfb16b4e983"
    empty = git("mktree").strip().decode()
    tip = commit(new,commit(old,commit(empty)))
    git("update-ref","refs/heads/main",tip)
    index = repo/".git/index"
    paths = ["blob/trees/main.rs","blob/addfile/src/lib.rt","blob/trees/src/lib.rt"]
    run("bigindex","read-tree","HEAD")
    initial = index.read_bytes()
    reference = repo/".git/oracle"
    reference.write_bytes(initial)
    names = git("ls-files","-z").split(b"\0")[:-1]
    additions = ["blob/multiadd/src/lib.rt","blob/multiadd/specs/Lib.antt"]
    assert len(names)==2349 and all(p.encode() not in names for p in additions)
    original = {p:git("cat-file","blob","HEAD:"+p) for p in paths}
    edits = {p:b+b"\n// mixed stage\n" for p,b in original.items()}
    edits.update({p:(here.parent/p.removeprefix("blob/")).read_bytes() for p in additions})
    paths = [paths[0],additions[0],paths[1],paths[2],additions[1]]
    for p in paths:
        (repo/p).parent.mkdir(parents=True,exist_ok=True)
        (repo/p).write_bytes(edits[p])
    args = ["--literal-pathspecs","add","--",*paths]
    assert run("mixedadd",*args)==oracle(*args)==b""
    assert git("ls-files","-sz")==oracle("ls-files","-sz")
    assert git("ls-files","-z").count(b"\0")==2351
    print("SOURCE 2351 staged entries including two new files and three edits")
    working = dict(edits)
    for p in paths[:2]:
        working[p] += b"// unstaged edit\n"
        (repo/p).write_bytes(working[p])
    lock = repo/".git/index.lock"
    lock.write_bytes(b"held")
    restore(paths[:2],[],128)
    assert lock.read_bytes()==b"held"
    lock.unlink()
    restore(paths+["missing"],[],128)
    restore(paths+paths[:1],[],128)
    assert not lock.exists()
    print("PASS held lock, missing final path and duplicate refused without index changes")
    want = b"".join((b"A" if p in additions else b"M")+b"\0"+p.encode()+b"\0" for p in sorted(paths[2:]))
    assert restore(paths[:2],paths[2:])==want
    print("PASS unstaged one new file and one edit, one addition and two edits remain")
    assert restore(paths[2:],[])==b"" and index.read_bytes()==initial
    print("PASS exact initial index recovered, all five working files preserved")
    a,b,c = b"a"*20,b"b"*20,b"c"*20
    drops = [(b"a",a)]
    req = [(b"b",b)]
    head = [(b"b",c)]
    mid = req+[(b"c",a)]
    oldrows = drops+mid
    good = head+mid[1:]
    cli.batch(drops,req,head,oldrows,mid,good)
    cli.batch(drops,[],[],drops,[],[])
    for ds,hs,m,ys in [([],head,mid,good),([(b"a",b)],head,mid,good),
                       (drops,head,mid,mid),(drops,head,mid,head),
                       (drops,[(b"c",c)],mid,good),(drops,head,good,good),
                       (drops,head,mid,head+[(b"c",b)])]:
        try:
            cli.batch(ds,req,hs,oldrows,m,ys)
        except subprocess.CalledProcessError as e:
            assert e.returncode==2
        else:
            raise AssertionError("accepted altered batch")
    print("PASS seven invalid batches refused including wrong dropped ID and crossed HEAD path")
