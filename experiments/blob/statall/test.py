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
    script = b"site/README.md"
    paths = git("ls-files","-z","--","blob/trees").split(b"\0")[:-1]
    assert len(paths)==14 and script not in paths
    git("checkout-index","-u","--",script,*paths)
    assert git("write-tree").strip()==new.encode()
    initial = index.read_bytes()
    reference.write_bytes(initial)
    initial_records,cache = cli.records(initial,git("ls-files","-z").split(b"\0")[:-1])
    assert cache.startswith(b"TREE") and all(any(initial_records[p][:24]) for p in paths+[script])
    print("SOURCE Git v2 index with TREE cache and 15 populated stat records")
    selected = set(paths)
    decoder = b"blob/trees/src/lib.rt"
    writer = b"blob/trees/main.rs"
    deleted = b"blob/trees/play.py"
    extra = b"blob/trees/untracked.rt"
    selected.add(extra)
    prefix = b"blob/trees"
    def local(path):
        return repo/os.fsdecode(path)
    bodies = {p:local(p).read_bytes() for p in paths}
    for p in (decoder,writer):
        local(p).write_bytes(bodies[p]+b"\n// local edit\n")
    local(deleted).unlink()
    local(extra).write_bytes(b"untracked\n")
    local(script).write_bytes(b"outside edit\n")
    print("SOURCE two edits, one deletion, an untracked file and an outside edit")

    def stage(directory,status=0):
        cmd = ["--literal-pathspecs","add","-A","--",directory]
        saved = index.read_bytes()
        working = {p:local(p).read_bytes() for p in paths+[script,extra] if p!=deleted}
        assert run("statall",*cmd,status=status)==b""
        assert all(local(p).read_bytes()==data for p,data in working.items())
        assert not local(deleted).exists()
        if status:
            assert index.read_bytes()==saved
            return
        for p in selected-{deleted}:
            assert git("cat-file","blob",b":"+p)==working[p]
        assert git("ls-files","-z","--",deleted)==b""
        return compare(cmd,2349)

    lock = repo/".git/index.lock"
    lock.write_bytes(b"held")
    stage(prefix,128)
    assert lock.read_bytes()==b"held"
    lock.unlink()
    stage(b"blob/tree",128)
    link = local(prefix)/"linked"
    link.symlink_to(local(script))
    stage(prefix,128)
    link.unlink()
    nested = local(prefix)/"nested"
    nested.mkdir()
    (nested/".git").mkdir()
    stage(prefix,128)
    (nested/".git").rmdir()
    nested.rmdir()
    print("PASS symlink and nested repository refused")
    bad = initial[:-20-len(cache)]+b"FAIL"+cache[4:]
    index.write_bytes(bad+hashlib.sha1(bad).digest())
    stage(prefix,128)
    index.write_bytes(initial)
    assert not lock.exists()
    print("PASS lock, partial name and unknown extension refused")
    prior = initial_records[decoder]
    fresh = bytes(24)+prior[24:28]+bytes(12)+prior[40:]
    stats = prior[:40]
    cli.verify(prefix,[(stats,prior,fresh,prior),(stats,b"",fresh,prior)])
    for directory,row in [(b"blob/tree",(stats,b"",fresh,prior)),(prefix,(stats,prior,fresh,fresh)),
            (prefix,(stats[:-1],prior,fresh,prior)),(prefix,(stats,prior,fresh,prior[:-1])),
            (b"blob/tree",(stats,prior,fresh,fresh)),(decoder,(stats,prior,fresh,fresh))]:
        try:
            cli.verify(directory,[row])
        except subprocess.CalledProcessError as e:
            assert e.returncode==2
        else:
            raise AssertionError("accepted invalid record selection")
    print("PASS six invalid record choices rejected")
    diff = b"M\0"+writer+b"\0D\0"+deleted+b"\0M\0"+decoder+b"\0"
    addition = b"A\0"+extra+b"\0"
    diff += addition
    assert stage(prefix)==diff
    print("PASS two edits, one deletion and one addition staged, 14 files read back")
    assert stage(prefix+b"/")==diff
    print("PASS trailing slash matched Git, outside edit excluded")
    for p in (decoder,writer):
        local(p).write_bytes(bodies[p])
    assert stage(prefix)==b"D\0"+deleted+b"\0"+addition
    print("PASS addition and deletion remain, all 2335 outside records unchanged")
