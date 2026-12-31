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
    prefix = "blob/recursivetree"
    paths = git("ls-files","-z","--",prefix).split(b"\0")[:-1]
    assert len(paths)==8 and git("ls-files","-z").count(b"\0")==2349
    script = b"site/build.mjs"
    git("checkout-index","--",*paths,script)
    (repo/"site/build.mjs").write_bytes(b"// local work\n")
    working = {p:(repo/os.fsdecode(p)).read_bytes() for p in paths+[script]}
    print("SOURCE 2349 index entries, 8 package files and a working site edit")
    def restore(depth,path,count=2349,status=0):
        args = ["--literal-pathspecs","restore","--staged","--source=HEAD~"+str(depth),"--",path]
        saved = index.read_bytes()
        assert run("rootrestore",*args,status=status)==b""
        assert all((repo/os.fsdecode(p)).read_bytes()==body for p,body in working.items())
        if status:
            assert index.read_bytes()==saved
            return
        return compare(args,count)

    lock = repo/".git/index.lock"
    lock.write_bytes(b"held")
    restore(1,".",status=128)
    assert lock.read_bytes()==b"held"
    lock.unlink()
    restore(3,".",status=128)
    restore("01",".",status=128)
    assert not lock.exists()
    print("PASS held lock and invalid first-parent sources refused")
    rows = [(line[50:],bytes.fromhex(line[7:47].decode())) for line in git("ls-files","-sz").split(b"\0")[:-1]]
    cli.audit(rows,initial)
    last = len(initial)-20-(62+len(rows[-1][0])+8)//8*8
    for pos in (last+40,last+62,last+24,len(initial)-21):
        damaged = bytearray(initial[:-20])
        damaged[pos] ^= 1
        try:
            cli.audit(rows,bytes(damaged)+hashlib.sha1(damaged).digest())
        except subprocess.CalledProcessError as e:
            assert e.returncode==2 and Path(e.cmd[0])==here/"candidate"
        else:
            raise AssertionError("accepted damaged final record")
    print("PASS last ID, path, mode and padding changes with fresh checksums refused")
    changes = restore(1,".",2336)
    assert changes.split(b"\0")[::2].count(b"D")==13
    assert changes.split(b"\0")[::2].count(b"M")==2
    print("PASS parent snapshot staged 13 deletions and 2 modifications")
    assert restore(0,".")==b"" and index.read_bytes()==initial
    print("PASS HEAD~0 recovered 2349 entries byte for byte")
    removed = restore(2,".",0)
    assert removed==b"".join(b"D\0"+p+b"\0" for p,_ in rows)
    print("PASS empty ancestor staged all 2349 deletions")
    assert restore(0,".")==b"" and index.read_bytes()==initial
    print("PASS full index recovered, working files and local edit preserved")
