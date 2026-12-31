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


def compare(a,b,fail=False):
    args = ["diff-tree","-r","--no-renames","--name-status","-z",a,b]
    result = subprocess.run([sys.executable,"-B",here/"cli.py",*args],cwd=repo,
                            env=isolated,capture_output=True,timeout=240)
    if fail:
        assert (result.returncode,result.stdout)==(128,b""),result.stderr
        return
    ref = git(*args)
    assert (result.returncode,result.stdout)==(0,ref),result.stderr
    codes = ref.split(b"\0")[:-1:2]
    print("MATCH",a,b,len(ref),"bytes",codes.count(b"A"),"added",
          codes.count(b"M"),"modified",codes.count(b"D"),"deleted")
    return ref


with tempfile.TemporaryDirectory() as tmp:
    repo = Path(tmp)
    git("init","-q","--template=","--object-format=sha1","-b","main")
    subprocess.run(["/git/git","unpack-objects","-q"],cwd=repo,
                   stdin=sys.stdin.buffer,check=True)
    old = "a63b22ed16404665f01c5fb49c7b5c1249312f4c"
    new = "d7e2f97d5415c4f43fcaa9e022a4cbfb16b4e983"
    for root,count in ((old,2336),(new,2349)):
        assert git("ls-tree","-rz",root).count(b"\0")==count
        print("INPUT",count,"files",root)
    tip = commit(new,commit(old))
    git("update-ref","refs/heads/main",tip)
    forward = compare("HEAD~1","HEAD")
    assert len(forward.split(b"\0"))==31
    print("SHA256",hashlib.sha256(forward).hexdigest())
    for c,p in zip(*[iter(forward.split(b"\0")[:-1])]*2):
        print(c.decode(),p.decode())
    compare("HEAD","HEAD~1")
    assert compare("HEAD","HEAD")==b""
    oid = git("rev-parse","HEAD:site").strip().decode()
    target = repo/".git/objects"/oid[:2]/oid[2:]
    saved = target.read_bytes()
    target.unlink()
    compare("HEAD~1","HEAD",True)
    target.write_bytes(saved)
    print("PASS missing final subtree refused without output")
    def make(n):
        ident = git("hash-object","-w","--stdin",data=n).strip()
        return git("mktree","-z",data=b"100644 blob "+ident+b"\tx\t\n\xff\0").strip()
    git("update-ref","refs/heads/main",commit(make(b"b"),commit(make(b"a"))))
    assert compare("HEAD~1","HEAD")==b"M\0x\t\n\xff\0"
    print("PASS raw tab, newline and non-UTF-8 path")
    one,two = b"1"*40,b"2"*40
    left,right = [(b"b",one)],[(b"b",two)]
    good = cli.row(b"b",one,two)
    assert cli.batch(b"a",left,right,good)==b"M\0b\0"
    for prev,data in [(b"b",good),(b"z",good),(b"a",b""),(b"a",good+good),
                      (b"a",cli.row(b"b",one,one)),(b"a",good[:2]+b"A"+good[3:])]:
        try:
            cli.batch(prev,left,right,data)
        except subprocess.CalledProcessError as err:
            assert err.returncode==2 and not err.stdout
        else:
            raise AssertionError("accepted bad batch")
    print("PASS six boundary and row changes refused")
