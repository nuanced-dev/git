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


def update(path,status=0,count=2349):
    args = ["--literal-pathspecs","add","--",path]
    before = index.read_bytes()
    assert run("biginsert",*args,status=status)==b""
    if status:
        assert index.read_bytes()==before
        return
    # Read back the candidate object before Git can write it.
    assert git("cat-file","blob",":"+path)==expected_body
    assert oracle(*args)==b""
    assert oracle("cat-file","blob",":"+path)==expected_body
    staged = git("ls-files","-sz")
    assert staged.count(b"\0")==count and staged==oracle("ls-files","-sz")
    assert run("bigstage","ls-files","-sz")==staged
    flags = ["diff","--cached","--no-renames","--name-status","-z","HEAD"]
    diff = run("bigcached",*flags)
    assert diff==oracle(*flags)==git(*flags)
    assert git("rev-parse","HEAD").strip()==tip and work.read_bytes()==expected_body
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
    target = "blob/trees/src/lib.rt"
    work = repo/target
    work.parent.mkdir(parents=True)
    work.write_bytes(b"unstaged")
    run("bigindex","read-tree","HEAD")
    initial = index.read_bytes()
    reference = repo/".git/oracle"
    reference.write_bytes(initial)
    original = git("rev-parse","HEAD:"+target).strip().decode()
    body = git("cat-file","blob",original)
    print("SOURCE",target,len(body),"bytes",2349,"entries")
    lock = repo/".git/index.lock"
    lock.write_bytes(b"held")
    update(target,128)
    assert lock.read_bytes()==b"held"
    lock.unlink()
    update("missing",128)
    work.unlink()
    work.symlink_to(reference)
    update(target,128)
    work.unlink()
    work.write_bytes(b"x"*100000)
    update(target,128)
    work.write_bytes(body)
    work.chmod(0o755)
    update(target,128)
    work.chmod(0o644)
    update("../outside",128)
    payload = initial[:12]+b"\x01"+initial[13:-20]
    index.write_bytes(payload+hashlib.sha1(payload).digest())
    update(target,128)
    assert not lock.exists()
    print("PASS lock, missing file, symlink, oversize, executable, traversal and stat data refused")
    index.write_bytes(initial)
    expected_body = body+b"\n// staged edit\n"
    work.write_bytes(expected_body)
    oid = git("hash-object","--stdin",data=expected_body).strip().decode()
    assert not (repo/".git/objects"/oid[:2]/oid[2:]).exists()
    assert update(target)==b"M\0"+target.encode()+b"\0"
    print("STAGED",len(expected_body),"bytes",oid)
    expected_body = body
    work.write_bytes(body)
    assert update(target)==b"" and index.read_bytes()==initial
    print("PASS staged blob, staged listing, cached diff and tree IDs match Git")
    print("PASS original index recovered and working bytes preserved at each add")
    target = "blob/bigadd/src/lib.rt"
    work = repo/target
    work.parent.mkdir(parents=True)
    expected_body = (here.parent/"bigadd/src/lib.rt").read_bytes()
    work.write_bytes(expected_body)
    oid = git("hash-object","--stdin",data=expected_body).strip().decode()
    assert not git("ls-files","--",target)
    assert not (repo/".git/objects"/oid[:2]/oid[2:]).exists()
    assert update(target,count=2350)==b"A\0"+target.encode()+b"\0"
    print("INSERT",target,len(expected_body),"bytes",oid)
    print("PASS 2350 staged paths including the new source match Git")
    conflict = work/"child"
    work.unlink()
    work.mkdir()
    conflict.write_bytes(b"collision")
    update(target+"/child",128)
    print("PASS file-directory collision refused without index changes")
    a,b = bytes.fromhex(original),bytes.fromhex(oid)
    oldrows = [(b"a",a),(b"c",a)]
    good = [(b"a",a),(b"b",b),(b"c",a)]
    cli.batch(b"b",b,expected_body,oldrows,good)
    for bad in (good[:1]+[(b"b",a)]+good[2:],good[:-1],good[::-1],
                [(b"a",b)]+good[1:],good+[(b"d",a)]):
        try:
            cli.batch(b"b",b,expected_body,oldrows,bad)
        except subprocess.CalledProcessError as e:
            assert e.returncode==2
        else:
            raise AssertionError("accepted altered batch")
    print("PASS wrong ID, omission, reorder, unrelated edit and extra path refused")
