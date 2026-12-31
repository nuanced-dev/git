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


def invoke(rev,status):
    r = subprocess.run([sys.executable,"-B",here/"cli.py","read-tree",rev],
                       cwd=repo,env=isolated,capture_output=True,timeout=240)
    assert (r.returncode,r.stdout)==(status,b""),r.stderr
    assert git("rev-parse","HEAD").strip()==tip
    assert list(repo.iterdir())==[repo/".git"]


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
    lock = repo/".git/index.lock"
    lock.write_bytes(b"held")
    invoke("HEAD",128)
    assert lock.read_bytes()==b"held" and not index.exists()
    lock.unlink()
    index.symlink_to("HEAD")
    invoke("HEAD",128)
    assert index.is_symlink()
    index.unlink()
    late = git("rev-parse","HEAD:site").strip().decode()
    obj = repo/".git/objects"/late[:2]/late[2:]
    saved = obj.read_bytes()
    obj.unlink()
    invoke("HEAD",128)
    assert not index.exists() and not lock.exists()
    obj.write_bytes(saved)
    print("PASS competing lock, symlink and missing late subtree refused")
    for rev,count,tree in (("HEAD",2349,new),("HEAD~1",2336,old),("HEAD~2",0,empty)):
        invoke(rev,0)
        data = index.read_bytes()
        assert data[:12]==b"DIRC\0\0\0\2"+count.to_bytes(4,"big")
        assert hashlib.sha1(data[:-20]).digest()==data[-20:]
        invoke(rev,128)
        assert index.read_bytes()==data and not lock.exists()
        staged = git("ls-files","-sz")
        assert staged.count(b"\0")==count
        assert git("write-tree").strip().decode()==tree
        index.unlink()
        git("read-tree",rev)
        assert git("ls-files","-sz")==staged
        index.unlink()
        git("update-index","-z","--index-info",data=git("ls-tree","-rz",rev))
        if not count:
            # Empty --index-info input leaves an absent index absent.
            assert not index.exists()
            oid = git("hash-object","-w","--stdin",data=b"temporary").strip().decode()
            git("update-index","--add","--cacheinfo","100644,"+oid+",tmp")
            git("update-index","--force-remove","tmp")
        assert index.read_bytes()==data
        index.unlink()
        print("MATCH",rev,count,"entries",len(data),"bytes",(count+127)//128,"batches")
        print("TREE",tree)
    print("PASS staged listings, write-tree IDs and synthetic index bytes match Git")
    print("PASS existing index, HEAD and working directory preserved")
    oid = bytes(range(20))
    for prev in (b"b",b"c"):
        try:
            cli.batch(prev,[(b"b",oid)])
        except subprocess.CalledProcessError as err:
            assert err.returncode==2 and not err.output
        else:
            raise AssertionError("accepted bad boundary")
    entries = [(b"a",oid)]+[(b"a.%03d"%i,oid) for i in range(127)]
    assert cli.encode(entries+[(b"b",oid)])[8:12]==(129).to_bytes(4,"big")
    try:
        cli.encode(entries+[(b"a/b",oid)])
    except ValueError:
        pass
    else:
        raise AssertionError("accepted distant file-directory collision")
    print("PASS repeated and reversed boundaries and distant file-directory conflict refused")
