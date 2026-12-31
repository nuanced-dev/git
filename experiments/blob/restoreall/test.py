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


def update(prefix,status=0):
    args = ["--literal-pathspecs","add","-u","--",prefix]
    before = index.read_bytes()
    assert run("trackedupdate",*args,status=status)==b""
    if status:
        assert index.read_bytes()==before
        return
    for p in changed:
        assert git("cat-file","blob",":"+p)==(repo/p).read_bytes()
    assert not git("ls-files","-z","--",deleted,extra)
    assert git("cat-file","blob",":"+outside)==git("cat-file","blob","HEAD:"+outside)
    return compare(args,2348)


def compare(args,count):
    assert oracle(*args)==b""
    staged = git("ls-files","-sz")
    assert staged.count(b"\0")==count and staged==oracle("ls-files","-sz")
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
    run("bigindex","read-tree","HEAD")
    initial = index.read_bytes()
    reference = repo/".git/oracle"
    reference.write_bytes(initial)
    prefix = "blob/trees"
    paths = git("ls-files","-z","--",prefix).split(b"\0")[:-1]
    assert len(paths)==14 and git("ls-files","-z").count(b"\0")==2349
    outside = "blob/addfile/src/lib.rt"
    git("checkout-index","--",*paths,outside)
    assert index.read_bytes()==initial
    print("SOURCE 14 package files in 2349 index entries")
    changed = [prefix+"/main.rs",prefix+"/src/lib.rt"]
    deleted = prefix+"/play.py"
    extra = prefix+"/untracked.rt"
    for p in changed+[outside]:
        f = repo/p
        f.write_bytes(f.read_bytes()+b"\n// update\n")
    (repo/extra).write_bytes(b"untracked\n")
    missing = repo/deleted
    missing.unlink()
    lock = repo/".git/index.lock"
    lock.write_bytes(b"held")
    update(prefix,128)
    assert lock.read_bytes()==b"held"
    lock.unlink()
    missing.symlink_to(reference)
    update(prefix,128)
    missing.unlink()
    missing.mkdir()
    update(prefix,128)
    missing.rmdir()
    update("blob/treesuffix",128)
    assert not lock.exists() and index.read_bytes()==initial
    print("PASS held lock, symlink, directory conflict and unmatched prefix refused")
    before = {p:(repo/p).read_bytes() for p in changed+[outside,extra]}
    want = b"".join((b"D" if p==deleted else b"M")+b"\0"+p.encode()+b"\0" for p in sorted(changed+[deleted]))
    assert update(prefix)==want
    print("PASS two edits and play.py deletion staged, 2348 entries match Git")
    args = ["--literal-pathspecs","add","--",extra]
    assert run("mixedadd",*args)==b""
    assert compare(args,2349)==want+b"A\0"+extra.encode()+b"\0"
    print("PASS one addition, two edits and one deletion staged")
    def restore(*paths,status=0):
        args = ["--literal-pathspecs","restore","--staged","--",*paths]
        saved = index.read_bytes()
        assert run("restoreall",*args,status=status)==b""
        assert before=={p:(repo/p).read_bytes() for p in before} and not missing.exists()
        if status:
            assert index.read_bytes()==saved
            return
        return compare(args,2349)

    lock.write_bytes(b"held")
    restore(deleted,status=128)
    assert lock.read_bytes()==b"held"
    lock.unlink()
    restore(deleted,deleted,status=128)
    restore(deleted,extra,prefix+"/unknown",status=128)
    assert not lock.exists()
    print("PASS lock, duplicate and unknown path refused without index changes")
    assert restore(deleted,extra,changed[0])==b"M\0"+changed[1].encode()+b"\0"
    assert not git("ls-files","-z","--",extra)
    assert git("cat-file","blob",":"+deleted)==git("cat-file","blob","HEAD:"+deleted)
    print("PASS addition, deletion and edit unstaged together")
    print("PASS only src/lib.rt remains staged")
    assert restore(changed[1])==b"" and index.read_bytes()==initial
    print("PASS initial 2349-entry index recovered byte for byte")
    print("PASS working deletion, edits and untracked file preserved")
    w = (b"c",b"d"*20)
    x,y,z = (b"a",b"a"*20),(b"b",b"b"*20),(b"b",b"c"*20)
    cli.batch([w],[x],[y],[z],[y,w],[y],[z],[x,z])
    # The insertion relation preserves each input stream. M156 checks global order.
    cli.batch([w],[x],[y],[z],[y,w],[y],[z],[z,x])
    try:
        cli.encode([z,x])
    except subprocess.CalledProcessError:
        pass
    else:
        raise AssertionError("encoder accepted reversed paths")
    print("PASS insertion alone permits reversed paths, index encoder refuses them")
    for bad in ([z],[x,y],[y,z],[(b"a",b"c"*20),z],[x,z,x]):
        try:
            cli.batch([w],[x],[y],[z],[y,w],[y],[z],bad)
        except subprocess.CalledProcessError as error:
            assert error.returncode==2
        else:
            raise AssertionError("accepted altered batch")
    print("PASS five altered batches rejected")
    for drops in ([],[x],[(b"c",b"e"*20)]):
        try:
            cli.batch(drops,[x],[y],[z],[y,w],[y],[z],[x,z])
        except subprocess.CalledProcessError as error:
            assert error.returncode==2
        else:
            raise AssertionError("accepted incorrect drop")
    print("PASS omitted, substituted and wrong-ID drops rejected")
