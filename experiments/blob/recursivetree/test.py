import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zlib
import hashlib

here = Path(__file__).resolve().parent
tree = "411c67b884274da4d2c5e27aa34fe3b852918eab"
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


def compare(rev,expected=0,reference=True):
    args = ["ls-tree","-rz",rev]
    r = subprocess.run([sys.executable,"-B",here/"cli.py",*args],cwd=repo,env=isolated,
                       capture_output=True,timeout=180)
    assert r.returncode==expected and (not expected or not r.stdout),(rev,r.stderr)
    if reference:
        g = subprocess.run(["/git/git",*args],cwd=repo,capture_output=True)
        assert (r.returncode,r.stdout)==(g.returncode,g.stdout),rev
    if not expected:
        print("MATCH",rev,r.stdout.count(b"\0"),"files",len(r.stdout),"bytes")
        print("SHA256",hashlib.sha256(r.stdout).hexdigest())
    return r.stdout


with tempfile.TemporaryDirectory() as tmp:
    repo = Path(tmp)
    git("init","-q","--template=","--object-format=sha1","-b","main")
    subprocess.run(["/git/git","unpack-objects","-q"],cwd=repo,
                   stdin=sys.stdin.buffer,check=True)
    empty = commit(git("mktree").strip())
    package = git("rev-parse",tree+":blob/trees").strip()
    initial = commit(package,empty)
    full = commit(tree,initial)
    blob = git("hash-object","-w","--stdin",data=b"payload").strip()
    row = b"100644 blob "+blob+b"\t"
    leaf = git("mktree","-z",data=row+b"x\t\n\xff\0").strip()
    folder = b"040000 tree "+leaf+b"\t"
    raw = git("mktree","-z",data=folder+b"a\0"+row+b"a.c\0"+row+b"a0\0"+folder+b"z\0").strip()
    tip = commit(raw,full,empty)
    git("update-ref","refs/heads/main",tip)
    assert compare("HEAD").count(b"x\t\n\xff")==2
    assert compare("HEAD~1").count(b"\0")==2147
    assert compare("HEAD~2").count(b"\0")==14
    assert compare("HEAD~3")==b""
    compare("HEAD~4",128)
    print("PASS merge first parent, repeated subtree, raw names and empty tree")
    late = git("rev-parse","HEAD~2:src").strip().decode()
    obj = repo/".git/objects"/late[:2]/late[2:]
    saved = obj.read_bytes()
    obj.unlink()
    compare("HEAD~2",128,False)
    obj.write_bytes(zlib.compress(zlib.decompress(saved)[:-1]+b"!"))
    compare("HEAD~2",128,False)
    obj.write_bytes(saved)
    bad = git("mktree","-z",data=row.replace(b"100644",b"100755")+b"file\0").strip()
    git("update-ref","refs/heads/main",commit(bad))
    assert git("ls-tree","-rz","HEAD")
    compare("HEAD",128,False)
    print("PASS missing and edited late trees and unsupported mode refused without output")
