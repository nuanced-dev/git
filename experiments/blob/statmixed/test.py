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
    assert all(records[p]==initial_records[p] for p in names if p not in selected)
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
    script = b"blob/statadd/src/lib.rt"
    paths = git("ls-files","-z","--","blob/trees").split(b"\0")[:-1]
    assert len(paths)==14 and script not in paths
    git("checkout-index","-u","--",*paths)
    assert git("write-tree").strip()==new.encode()
    initial = index.read_bytes()
    reference.write_bytes(initial)
    initial_records,cache = cli.records(initial,git("ls-files","-z").split(b"\0")[:-1])
    assert cache.startswith(b"TREE") and all(any(initial_records[p][:24]) for p in paths)
    print("SOURCE Git v2 index with TREE cache and 14 populated stat records")
    spec = b"blob/statadd/specs/Lib.antt"
    decoder = b"blob/trees/src/lib.rt"
    selected = [decoder,script,spec]
    for p in (script,spec):
        assert p not in initial_records
        dest = repo/os.fsdecode(p)
        dest.parent.mkdir(parents=True)
        dest.write_bytes((here.parent/os.fsdecode(p[5:])).read_bytes())
        paths.append(p)
    file = repo/os.fsdecode(decoder)
    body = file.read_bytes()
    file.write_bytes(body+b"\n// staged decoder edit\n")
    print("SOURCE two new M188 files and one decoder edit")

    def stage(args,status=0):
        cmd = ["--literal-pathspecs","add","--",*args]
        saved = index.read_bytes()
        working = {p:(repo/os.fsdecode(p)).read_bytes() for p in paths}
        assert run("statmixed",*cmd,status=status)==b""
        assert all((repo/os.fsdecode(p)).read_bytes()==data for p,data in working.items())
        if status:
            assert index.read_bytes()==saved
            return
        for p in selected:
            assert git("cat-file","blob",b":"+p)==working[p]
        return compare(cmd,2351)

    lock = repo/".git/index.lock"
    lock.write_bytes(b"held")
    stage(selected,128)
    assert lock.read_bytes()==b"held"
    lock.unlink()
    stage(selected+[b"missing"],128)
    stage(selected+[script],128)
    bad = initial[:-20-len(cache)]+b"FAIL"+cache[4:]
    index.write_bytes(bad+hashlib.sha1(bad).digest())
    stage(selected,128)
    index.write_bytes(initial)
    assert not lock.exists()
    print("PASS lock, missing last file, duplicate and unknown extension refused")
    prior = initial_records[decoder]
    fresh = bytes(24)+prior[24:28]+bytes(12)+prior[40:]
    stats = prior[:40]
    cli.verify([(b"",b"",prior,fresh,prior),(decoder,stats,b"",fresh,prior)])
    for row in [(script,stats,prior,fresh,prior),(decoder,stats,b"",fresh,fresh),
                (b"",b"",b"",fresh,prior),(decoder,stats[:-1],prior,fresh,prior),
                (b"",b"",prior,fresh,fresh),(decoder,stats,prior,fresh,prior[:-1])]:
        try:
            cli.verify([row])
        except subprocess.CalledProcessError as e:
            assert e.returncode==2
        else:
            raise AssertionError("accepted invalid record selection")
    print("PASS six invalid record choices rejected")
    adds = b"A\0"+spec+b"\0A\0"+script+b"\0"
    assert stage(selected)==adds+b"M\0"+decoder+b"\0"
    print("PASS all three staged files read back before Git add")
    assert stage(selected[::-1])==adds+b"M\0"+decoder+b"\0"
    print("PASS reversed requests matched Git without duplicate entries")
    file.write_bytes(body)
    assert stage(selected)==adds
    print("PASS only two additions remain, all 2348 unrelated records unchanged")
