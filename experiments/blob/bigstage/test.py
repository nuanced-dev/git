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


sys.path.insert(0,str(here.parent))
from bigindex.cli import encode


def check(expected=None):
    before = index.read_bytes() if index.exists() else None
    r = subprocess.run([sys.executable,"-B",here/"cli.py","ls-files","-sz"],
                       cwd=repo,env=isolated,capture_output=True,timeout=30)
    assert (r.returncode,r.stdout)==((128,b"") if expected is None else (0,expected)),r.stderr
    assert (index.read_bytes() if index.exists() else None)==before


def seal(body):
    return body+hashlib.sha1(body).digest()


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
    check(git("ls-files","-sz"))
    for rev,count in (("HEAD",2349),("HEAD~1",2336),("HEAD~2",0)):
        subprocess.run([sys.executable,"-B",here.parent/"bigindex/cli.py","read-tree",rev],
                       cwd=repo,env=isolated,check=True,timeout=240)
        data = index.read_bytes()
        staged = git("ls-files","-sz")
        assert staged.count(b"\0")==count
        check(staged)
        index.unlink()
        git("read-tree",rev)
        assert git("ls-files","-sz")==staged
        check(staged)
        index.unlink()
        print("MATCH",rev,count,"entries",len(staged),"output bytes",(count+127)//128,"batches")
    print("PASS Git and Git Verified indexes give identical staged rows")
    entries = [(b"f%04d"%i,bytes(range(20))) for i in range(256)]
    entries.append((b"z\t\n\xffx",bytes(range(20))))
    for n in (127,128,129,256,257):
        data = encode(entries[:n])
        index.write_bytes(data)
        check(git("ls-files","-sz"))
    print("PASS 127, 128, 129, 256 and 257 entries including raw path bytes")
    body = data[:-20]
    last = 12+256*72
    assert body[last+62:last+67]==entries[-1][0]
    for bad in (body[:-1],body[:-1]+b"x",body[:last+62]+b"f0255"+body[last+67:],
                body[:last+62]+b"f0254"+body[last+67:],body+b"TREE\0\0\0\1",
                body+b"abcd\0\0\0\0",body[:8]+(258).to_bytes(4,"big")+body[12:]):
        index.write_bytes(seal(bad))
        check()
    index.write_bytes(data[:-1]+bytes([data[-1]^1]))
    check()
    print("PASS eight damaged or unsupported indexes refused without partial output")
