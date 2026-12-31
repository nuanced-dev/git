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
    assert run("multirestore",*args,status=status)==b""
    assert all((repo/p).read_bytes()==working[p] for p in paths)
    if status:
        assert index.read_bytes()==before
        return
    assert oracle(*args)==b""
    for p in paths:
        expected = edits[p] if p in remaining else original[p]
        assert git("cat-file","blob",":"+p)==oracle("cat-file","blob",":"+p)==expected
    staged = git("ls-files","-sz")
    assert staged.count(b"\0")==2349 and staged==oracle("ls-files","-sz")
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
    slots = [names.index(p.encode())//128 for p in paths]
    assert len(names)==2349 and len(set(slots))==2
    print("SOURCE",len(names),"entries, three tracked edits in batches",*[i+1 for i in slots])
    original = {p:git("cat-file","blob","HEAD:"+p) for p in paths}
    edits = {p:b+b"\n// multi-file stage\n" for p,b in original.items()}
    for p in paths:
        (repo/p).parent.mkdir(parents=True,exist_ok=True)
    for p in paths:
        (repo/p).write_bytes(edits[p])
    args = ["--literal-pathspecs","add","--",*paths]
    assert run("multiadd",*args)==oracle(*args)==b""
    assert git("ls-files","-sz")==oracle("ls-files","-sz")
    working = dict(edits)
    working[paths[0]] += b"// unstaged edit\n"
    (repo/paths[0]).write_bytes(working[paths[0]])
    lock = repo/".git/index.lock"
    lock.write_bytes(b"held")
    restore(paths[:2],[],128)
    assert lock.read_bytes()==b"held"
    lock.unlink()
    restore(paths+["missing"],[],128)
    restore(paths+paths[:1],[],128)
    assert not lock.exists()
    print("PASS held lock, missing final path and duplicate refused without index changes")
    assert restore(paths[:2],paths[2:])==b"M\0"+paths[2].encode()+b"\0"
    print("PASS unstaged two paths, only blob/trees/src/lib.rt remains staged")
    assert restore(paths[2:],[])==b"" and index.read_bytes()==initial
    print("PASS exact initial index recovered, all working edits preserved")
    a,b = b"a"*20,b"b"*20
    oldrows = [(b"a",a),(b"b",a)]
    req = oldrows[:1]
    head = [(b"a",b)]
    good = head+oldrows[1:]
    cli.batch(req,head,oldrows,good)
    for rs,hs,ys in [(head,head,good),(req,[(b"b",b)],[oldrows[0],(b"b",b)]),
                     (req,head,oldrows),(req,head,head),(req,[],oldrows),
                     (req,head,head+[(b"b",b)])]:
        try:
            cli.batch(rs,hs,oldrows,ys)
        except subprocess.CalledProcessError as e:
            assert e.returncode==2
        else:
            raise AssertionError("accepted altered batch")
    print("PASS six invalid batches refused including stale IDs and crossed paths")
