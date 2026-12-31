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


def update(paths,status=0):
    args = ["--literal-pathspecs","add","--",*paths]
    before = index.read_bytes()
    assert run("mixedadd",*args,status=status)==b""
    if status:
        assert index.read_bytes()==before
        return
    for p in paths:
        assert git("cat-file","blob",":"+p)==(repo/p).read_bytes()
    assert oracle(*args)==b""
    for p in paths:
        assert oracle("cat-file","blob",":"+p)==(repo/p).read_bytes()
    staged = git("ls-files","-sz")
    assert staged.count(b"\0")==2351 and staged==oracle("ls-files","-sz")
    assert run("bigstage","ls-files","-sz")==staged
    flags = ["diff","--cached","--no-renames","--name-status","-z","HEAD"]
    diff = run("bigcached",*flags)
    assert diff==oracle(*flags)==git(*flags)
    assert git("rev-parse","HEAD").strip()==tip
    # write-tree adds a TREE extension. Use disposable copies for both calls.
    original = reference.read_bytes()
    expected = oracle("write-tree")
    reference.write_bytes(index.read_bytes())
    assert oracle("write-tree")==expected
    reference.write_bytes(original)
    print("MATCH",len(staged),"staged bytes",len(diff),"diff bytes",expected.strip().decode())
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
    assert len(names)==2349
    additions = ["blob/multiadd/src/lib.rt","blob/multiadd/specs/Lib.antt"]
    assert all(p.encode() not in names for p in additions)
    edits = {p:git("cat-file","blob","HEAD:"+p)+b"\n// mixed stage\n" for p in paths}
    edits.update({p:(here.parent/p.removeprefix("blob/")).read_bytes() for p in additions})
    paths = [paths[0],additions[0],paths[1],paths[2],additions[1]]
    slots = sorted(names+[p.encode() for p in additions])
    print("SOURCE",len(names),"entries, requested batches",*[1+slots.index(p.encode())//128 for p in paths])
    conflict = repo/"blob/trees"
    conflict.parent.mkdir()
    conflict.write_bytes(b"file over directory")
    update(["blob/trees"],128)
    conflict.unlink()
    for p in paths:
        (repo/p).parent.mkdir(parents=True,exist_ok=True)
    for p in paths[:-1]:
        (repo/p).write_bytes(edits[p])
    lock = repo/".git/index.lock"
    update(paths,128)
    assert not lock.exists()
    for body in edits.values():
        oid = git("hash-object","--stdin",data=body).strip().decode()
        assert not (repo/".git/objects"/oid[:2]/oid[2:]).exists()
    print("PASS missing final file left index and object store unchanged for all five paths")
    last = repo/paths[-1]
    last.symlink_to(reference)
    update(paths,128)
    last.unlink()
    last.write_bytes(edits[paths[-1]])
    lock.write_bytes(b"held")
    update(paths,128)
    assert lock.read_bytes()==b"held"
    lock.unlink()
    update(paths+paths[:1],128)
    assert not lock.exists() and index.read_bytes()==initial
    print("PASS file-directory conflict, missing file, symlink, held lock and duplicate refused")
    expected = b"".join((b"A" if p in additions else b"M")+b"\0"+p.encode()+b"\0" for p in sorted(paths))
    assert update(paths)==expected
    assert all((repo/p).read_bytes()==b for p,b in edits.items())
    print("PASS 2351 entries, two new sources and three tracked edits match Git")
    saved = index.read_bytes()
    assert update(paths[::-1])==expected and index.read_bytes()==saved
    print("PASS reverse repeat preserved the exact index and working files")
    assert all((repo/p).read_bytes()==b for p,b in edits.items())
    a,b,c = b"a"*20,b"b"*20,b"c"*20
    oldrows = [(b"b",a),(b"d",a)]
    changes = [(b"b",b)]
    mid = changes+oldrows[1:]
    adds = [(b"a",c),(b"c",b),(b"e",a)]
    good = sorted(mid+adds)
    cli.batch(changes,adds,oldrows,mid,good)
    cli.batch([],adds,[],[],adds)
    for ins,m,ys in [(adds,mid,good[:-1]),(adds[::-1],mid,good),
                     (adds,mid,[(b"a",a)]+good[1:]),(adds,oldrows,good),
                     (adds,mid,good[1:]),(adds,mid,good+good[:1]),
                     (adds,mid,good[:3]+[(b"d",b)]+good[4:])]:
        try:
            cli.batch(changes,ins,oldrows,m,ys)
        except subprocess.CalledProcessError as e:
            assert e.returncode==2
        else:
            raise AssertionError("accepted altered batch")
    print("PASS insertions at start, middle and end, empty base and seven negative batches")
