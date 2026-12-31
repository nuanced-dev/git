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


def compare(args,count):
    assert oracle(*args)==b""
    staged = git("ls-files","-sz")
    assert staged.count(b"\0")==count and staged==oracle("ls-files","-sz")
    assert run("bigstage","ls-files","-sz")==staged
    names = [line[50:] for line in staged.split(b"\0")[:-1]]
    records,extension = cli.records(index.read_bytes(),names)
    expected_records,_ = cli.records(reference.read_bytes(),names)
    assert not extension and records==expected_records
    assert all(records[p]==initial_records[p] for p in names if p!=script)
    assert any(records[script][:24]+records[script][28:40])
    print("MATCH",len(records),"complete records including cached metadata")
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
    git("read-tree","HEAD")
    initial = index.read_bytes()
    reference = repo/".git/oracle"
    reference.write_bytes(initial)
    script = b"blob/trees/src/lib.rt"
    paths = git("ls-files","-z","--","blob/trees").split(b"\0")[:-1]
    assert len(paths)==14 and script in paths
    git("checkout-index","-u","--",*paths)
    assert git("write-tree").strip()==new.encode()
    initial = index.read_bytes()
    reference.write_bytes(initial)
    initial_records,cache = cli.records(initial,git("ls-files","-z").split(b"\0")[:-1])
    assert cache.startswith(b"TREE") and all(any(initial_records[p][:24]) for p in paths)
    print("SOURCE Git v2 index with TREE cache and 14 populated stat records")
    file = repo/os.fsdecode(script)
    body = file.read_bytes()
    original = git("rev-parse",":blob/trees/src/lib.rt").strip()
    edit = body+b"\n// staged edit\n"
    other = git("hash-object","--stdin",data=edit).strip()
    obj = repo/".git/objects"/other[:2].decode()/other[2:].decode()
    assert not obj.exists()

    def stage(path=script,status=0):
        args = ["--literal-pathspecs","add","--",path]
        saved = index.read_bytes()
        working = {p:(repo/os.fsdecode(p)).read_bytes() for p in paths}
        assert run("statadd",*args,status=status)==b""
        assert all((repo/os.fsdecode(p)).read_bytes()==data for p,data in working.items())
        if status:
            assert index.read_bytes()==saved
            return
        assert git("cat-file","blob",":blob/trees/src/lib.rt")==working[script]
        return compare(args,2349)

    lock = repo/".git/index.lock"
    lock.write_bytes(b"held")
    stage(status=128)
    assert lock.read_bytes()==b"held"
    lock.unlink()
    (repo/"unknown").write_bytes(b"new")
    stage(b"unknown",128)
    saved = repo/"saved"
    file.rename(saved)
    file.symlink_to(saved)
    stage(status=128)
    file.unlink()
    saved.rename(file)
    bad = initial[:-20-len(cache)]+b"FAIL"+cache[4:]
    index.write_bytes(bad+hashlib.sha1(bad).digest())
    stage(status=128)
    index.write_bytes(initial)
    assert not lock.exists()
    print("PASS held lock, untracked file, symlink and unknown extension refused")
    prior = initial_records[script]
    fresh = bytes(24)+prior[24:28]+bytes(12)+prior[40:]
    changed = fresh[:40]+bytes.fromhex(other.decode())+fresh[60:]
    stats = prior[:40]
    result = stats+changed[40:]
    sibling = b"blob/trees/main.rs"
    cli.verify(script,stats,[(prior,changed,result)])
    for path,observed,triple in [(script,stats,(prior,changed,changed)),
            (script,stats,(prior,changed,prior)),(script,stats[:-1],(prior,changed,result)),
            (script,stats,(prior,prior,prior)),(script,stats,(b"",fresh,prior)),
            (sibling,stats,(prior,fresh,fresh)),(sibling,stats,(prior,changed,prior)),
            (script,stats,(initial_records[sibling],fresh,prior))]:
        try:
            cli.verify(path,observed,[triple])
        except subprocess.CalledProcessError as e:
            assert e.returncode==2
        else:
            raise AssertionError("accepted invalid record selection")
    print("PASS eight invalid record choices rejected")
    file.write_bytes(edit)
    assert stage()==b"M\0"+script+b"\0"
    assert obj.exists() and git("rev-parse",":blob/trees/src/lib.rt").strip()==other
    print("PASS edited decoder staged and read back before Git add")
    assert stage()==b"M\0"+script+b"\0"
    print("PASS repeated add matched cached metadata")
    file.write_bytes(body)
    assert stage()==b""
    assert git("rev-parse",":blob/trees/src/lib.rt").strip()==original
    print("PASS original decoder restored, all 2348 other records unchanged")
