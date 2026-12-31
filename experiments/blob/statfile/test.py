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
    assert records[stable]==initial_records[stable]
    assert not any(records[script][:24]+records[script][28:40])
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
    prefix = "blob/recursivetree"
    paths = git("ls-files","-z","--",prefix).split(b"\0")[:-1]
    assert len(paths)==8 and git("ls-files","-z").count(b"\0")==2349
    script = b"site/build.mjs"
    stable = b"site/README.md"
    git("checkout-index","-u","--",*paths,script,stable)
    assert git("write-tree").strip()==new.encode()
    initial = index.read_bytes()
    reference.write_bytes(initial)
    initial_records,cache = cli.records(initial,git("ls-files","-z").split(b"\0")[:-1])
    assert cache.startswith(b"TREE") and all(any(initial_records[p][:24]) for p in paths+[script,stable])
    print("SOURCE Git v2 index with TREE cache and 10 populated stat records")
    (repo/"site/build.mjs").write_bytes(b"// local work\n")
    working = {p:(repo/os.fsdecode(p)).read_bytes() for p in paths+[script,stable]}
    print("SOURCE 2349 index entries, 8 package files and a working site edit")
    def restore(depth,path,count=2349,status=0):
        args = ["--literal-pathspecs","restore","--staged","--source=HEAD~"+str(depth),"--",path]
        saved = index.read_bytes()
        assert run("statfile",*args,status=status)==b""
        assert all((repo/os.fsdecode(p)).read_bytes()==body for p,body in working.items())
        if status:
            assert index.read_bytes()==saved
            return
        return compare(args,count)

    lock = repo/".git/index.lock"
    lock.write_bytes(b"held")
    restore(1,script,status=128)
    assert lock.read_bytes()==b"held"
    lock.unlink()
    restore(3,script,status=128)
    restore("01",script,status=128)
    assert not lock.exists()
    print("PASS held lock and invalid first-parent sources refused")
    bad = initial[:-20-len(cache)]+b"FAIL"+cache[4:]
    index.write_bytes(bad+hashlib.sha1(bad).digest())
    restore(1,script,status=128)
    index.write_bytes(initial)
    print("PASS unknown extension refused without index replacement")
    prior = initial_records[stable]
    fresh = bytes(24)+prior[24:28]+bytes(12)+prior[40:]
    changed = fresh[:40]+bytes([fresh[40]^1])+fresh[41:]
    cli.verify(stable,[(prior,fresh,prior),(prior,changed,changed),(b"",fresh,fresh)])
    for triple in [(prior,fresh,fresh),(prior,changed,prior),(prior,changed,prior[:40]+changed[40:]),
                   (initial_records[script],fresh,fresh),(prior,prior,prior),(b"",fresh,prior)]:
        try:
            cli.verify(stable,[triple])
        except subprocess.CalledProcessError as e:
            assert e.returncode==2
        else:
            raise AssertionError("accepted invalid stat reuse")
    print("PASS six invalid stat choices rejected")
    for other in (b"site",script,b"site/README"):
        cli.verify(other,[(prior,fresh,prior)])
        for triple in [(prior,changed,changed),(b"",fresh,fresh)]:
            try:
                cli.verify(other,[triple])
            except subprocess.CalledProcessError as e:
                assert e.returncode==2
            else:
                raise AssertionError("accepted outside record change")
    print("PASS six outside substitutions and insertions refused")
    site_change = b"M\0"+script+b"\0"
    assert restore(1,script)==site_change
    site_rows,_ = cli.records(index.read_bytes(),git("ls-files","-z").split(b"\0")[:-1])
    assert all(site_rows[p]==initial_records[p] for p in paths)
    print("PASS parent site staged, eight package records retained byte for byte")
    chosen = b"blob/recursivetree/main.rs"
    restore(1,prefix,status=128)
    restore(1,chosen+b"/",status=128)
    assert restore(1,chosen,2348)==b"D\0"+chosen+b"\0"+site_change
    fewer,_ = cli.records(index.read_bytes(),git("ls-files","-z").split(b"\0")[:-1])
    assert fewer=={p:r for p,r in site_rows.items() if p!=chosen}
    print("PASS one deletion staged, seven siblings and staged site change preserved")
    assert restore(0,chosen)==site_change
    print("PASS main.rs restored, site edit still staged")
    assert restore(0,script)==b""
    print("PASS all 2349 records match Git, working edit and package files preserved")
