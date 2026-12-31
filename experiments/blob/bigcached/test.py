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
flags = ["diff","--cached","--no-renames","--name-status","-z"]


def check(rev,damaged=False):
    before = index.read_bytes()
    args = flags+[rev]
    expected = (128,b"") if damaged else (0,git(*args))
    r = subprocess.run([sys.executable,"-B",here/"cli.py",*args],
                       cwd=repo,env=isolated,capture_output=True,timeout=240)
    assert (r.returncode,r.stdout)==expected,r.stderr
    assert index.read_bytes()==before and git("rev-parse","HEAD").strip()==tip
    if not damaged:
        codes = r.stdout.split(b"\0")[:-1:2]
        print("MATCH",rev,"to",source,len(r.stdout),"bytes",
              codes.count(b"A"),"added",codes.count(b"M"),"modified",codes.count(b"D"),"deleted")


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
    for source,bases in (("HEAD",["HEAD~1","HEAD","HEAD~2"]),("HEAD~1",["HEAD"]),("HEAD~2",["HEAD"])):
        subprocess.run([sys.executable,"-B",here.parent/"bigindex/cli.py","read-tree",source],
                       cwd=repo,env=isolated,check=True,timeout=240)
        for base in bases:
            check(base)
        if source=="HEAD":
            body = index.read_bytes()[:-21]+b"x"
            index.write_bytes(body+hashlib.sha1(body).digest())
            check("HEAD~1",True)
            print("PASS damaged last record refused without partial output")
        index.unlink()
    git("read-tree","HEAD")
    source = "Git-index"
    (repo/"unstaged").write_bytes(b"ignored")
    check("HEAD~1")
    p,h = b"x\t\n\xff",b"a"*40
    raw = b"100644 "+h+b" 0\t"+p+b"\0"
    def batch(b):
        return cli.batch(b"",[],[(p,h)],b,cli.row(p,b"",h))
    assert batch(raw)==b"A\0"+p+b"\0"
    for bad in (raw.replace(h,b"b"*40),raw[:-2]+b"q\0",raw[:-1],raw+raw,
                raw.replace(b"644",b"755"),raw.replace(b" 0",b" 2")):
        try:
            batch(bad)
        except subprocess.CalledProcessError as err:
            assert err.returncode==2 and not err.output
        else:
            raise AssertionError("accepted wrong staged bytes")
    print("PASS six staged row substitutions refused and raw path retained")
