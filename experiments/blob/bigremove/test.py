import os
from pathlib import Path
import subprocess
import sys
import tempfile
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


def update(path,count,remove=True):
    args = ["update-index","--force-remove","--",path] if remove else ["--literal-pathspecs","add","--",path]
    work = repo/path
    before = work.read_bytes()
    assert run("bigremove" if remove else "biginsert",*args)==b""
    assert work.read_bytes()==before
    assert oracle(*args)==b""
    staged = git("ls-files","-sz")
    assert staged.count(b"\0")==count and staged==oracle("ls-files","-sz")
    assert run("bigstage","ls-files","-sz")==staged
    flags = ["diff","--cached","--no-renames","--name-status","-z","HEAD"]
    diff = run("bigcached",*flags)
    assert diff==oracle(*flags)==git(*flags)
    assert git("rev-parse","HEAD").strip()==tip and work.read_bytes()==before
    # write-tree adds a TREE extension. Use disposable copies for both calls.
    original = reference.read_bytes()
    expected = oracle("write-tree")
    reference.write_bytes(index.read_bytes())
    assert oracle("write-tree")==expected
    reference.write_bytes(original)
    print("MATCH",count,"paths",len(staged),"staged bytes",len(diff),"diff bytes",expected.strip().decode())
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
    target = "blob/bigadd/src/lib.rt"
    work = repo/target
    work.parent.mkdir(parents=True)
    work.write_bytes((here.parent/"bigadd/src/lib.rt").read_bytes())
    assert update(target,2350,False)==b"A\0"+target.encode()+b"\0"
    work.write_bytes(work.read_bytes()+b"\n// still editing\n")
    assert update(target,2349)==b"" and index.read_bytes()==initial
    print("PASS unstage new source, recover exact index and keep later working edit")
    decoder = "blob/trees/src/lib.rt"
    path = repo/decoder
    path.parent.mkdir(parents=True)
    body = git("cat-file","blob","HEAD:"+decoder)
    path.write_bytes(body+b"\n// unsaved change\n")
    args = ["update-index","--force-remove","--"]
    lock = repo/".git/index.lock"
    lock.write_bytes(b"held")
    run("bigremove",*args,decoder,status=128)
    assert lock.read_bytes()==b"held" and index.read_bytes()==initial
    lock.unlink()
    run("bigremove",*args,target,status=128)
    assert index.read_bytes()==initial
    index.unlink()
    index.symlink_to(reference)
    run("bigremove",*args,decoder,status=128)
    assert index.is_symlink() and reference.read_bytes()==initial
    index.unlink()
    payload = initial[:12]+b"\x01"+initial[13:-20]
    changed = payload+hashlib.sha1(payload).digest()
    index.write_bytes(changed)
    run("bigremove",*args,decoder,status=128)
    assert index.read_bytes()==changed and not lock.exists()
    print("PASS competing lock, absent target, symlink and stat data refused")
    index.write_bytes(initial)
    assert update(decoder,2348)==b"D\0"+decoder.encode()+b"\0"
    assert path.read_bytes()==body+b"\n// unsaved change\n"
    print("PASS tracked decoder deletion staged while working edit survives")
    path.write_bytes(body)
    assert update(decoder,2349,False)==b"" and index.read_bytes()==initial
    print("PASS re-add restores original index and tree")
    a,b = bytes(range(20)),bytes(range(1,21))
    group = [(b"a",a),(b"b",b),(b"c",a)]
    keep = group[::2]
    cli.batch(b"b",b,1,group,keep)
    for oid,n,rows in ((a,1,keep),(b,0,keep),(b,1,group),(b,1,keep[::-1]),
                       (b,1,[(b"a",b),keep[1]]),(b,2,keep[:1])):
        try:
            cli.batch(b"b",oid,n,group,rows)
        except subprocess.CalledProcessError as e:
            assert e.returncode==2
        else:
            raise AssertionError("accepted incorrect removal")
    print("PASS six incorrect removal batches refused")
