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
    assert git("ls-files","-sz").count(b"\0")==2349
    flags = ["--literal-pathspecs","status","--porcelain=v1","-z","--untracked-files=no","--",target]

    def compare(label,status):
        snapshot = index.read_bytes()
        reference.write_bytes(snapshot)
        content = work.read_bytes() if work.exists() else None
        result = run("bigstatus",*flags)
        expected = status.encode()+b" "+target.encode()+b"\0" if status else b""
        assert result==oracle(*flags)==expected,(label,result)
        assert index.read_bytes()==snapshot
        assert (work.read_bytes() if work.exists() else None)==content
        print("MATCH",label,repr(status) if status else "clean",len(result),"output bytes")

    work.write_bytes(body)
    compare("original","")
    work.write_bytes(body[:-1]+bytes([body[-1]^1]))
    compare("last-byte"," M")
    work.unlink()
    compare("missing"," D")
    work.write_bytes(body+b"\n// staged edit\n")
    compare("edit"," M")
    run("bigadd","--literal-pathspecs","add","--",target)
    assert git("cat-file","blob",":"+target)==work.read_bytes()!=body
    compare("staged","M ")
    work.write_bytes(body)
    compare("back-to-HEAD","MM")
    work.write_bytes(b"")
    compare("empty","MM")
    work.write_bytes(b"\0\xff"*49999+b"!")
    compare("binary-99999","MM")
    work.unlink()
    compare("deleted","MD")
    snapshot = index.read_bytes()
    work.symlink_to(reference)
    run("bigstatus",*flags,status=128)
    work.unlink()
    work.write_bytes(bytes(100000))
    run("bigstatus",*flags,status=128)
    work.write_bytes(body)
    work.chmod(0o755)
    run("bigstatus",*flags,status=128)
    work.chmod(0o644)
    assert index.read_bytes()==snapshot
    run("bigstatus",*flags[:-1],"../outside",status=128)
    index.write_bytes(snapshot[:-1]+bytes([snapshot[-1]^1]))
    run("bigstatus",*flags,status=128)
    index.write_bytes(snapshot)
    staged_id = git("rev-parse",":"+target).strip().decode()
    obj = repo/".git/objects"/staged_id[:2]/staged_id[2:]
    obj.write_bytes(zlib.compress(b"blob 1\0x"))
    run("bigstatus",*flags,status=128)
    assert index.read_bytes()==snapshot and work.read_bytes()==body
    print("PASS symlink, oversize, executable, traversal, checksum and wrong blob refused")
    print("PASS index and working bytes preserved across nine Git comparisons")
