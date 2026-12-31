import os
from pathlib import Path
import subprocess
import sys
import tempfile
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
                       cwd=repo,env=isolated,capture_output=True,timeout=900)
    assert r.returncode==status,r.stderr
    if status:
        assert not r.stdout
    return r.stdout


import zlib


def init(path):
    path.mkdir()
    subprocess.run(["/git/git","init","-q","--template=","--object-format=sha1","-b","main"],
                   cwd=path,check=True)


def objects(path):
    result = {}
    for obj in (path/".git/objects").glob("??/*"):
        oid = obj.parent.name+obj.name
        raw = zlib.decompress(obj.read_bytes())
        assert raw.startswith(b"tree ") and hashlib.sha1(raw).hexdigest()==oid
        result[oid] = raw
    return result


def compare(label,data,count,expected=None):
    global repo
    repo = base/(label+"-candidate")
    init(repo)
    index = repo/".git/index"
    index.write_bytes(data)
    assert not objects(repo)
    result = run("bigtree","write-tree","--missing-ok")
    assert index.read_bytes()==data
    actual = objects(repo)
    listing = git("ls-tree","-rz",result.strip())
    assert listing.count(b"\0")==count
    repo = base/(label+"-git")
    init(repo)
    (repo/".git/index").write_bytes(data)
    assert git("write-tree","--missing-ok")==result
    assert git("ls-tree","-rz",result.strip())==listing
    assert objects(repo)==actual
    if expected:
        assert result.strip().decode()==expected
    print("MATCH",label,count,"paths",len(actual),"tree objects",result.strip().decode())


with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    repo = base/"source"
    init(repo)
    subprocess.run(["/git/git","unpack-objects","-q"],cwd=repo,stdin=sys.stdin.buffer,check=True)
    root = "d7e2f97d5415c4f43fcaa9e022a4cbfb16b4e983"
    git("update-ref","refs/heads/main",commit(root))
    run("bigindex","read-tree","HEAD")
    index = repo/".git/index"
    before = index.read_bytes()
    name = "blob/bigadd/src/lib.rt"
    work = repo/name
    work.parent.mkdir(parents=True)
    work.write_bytes((here.parent/"bigadd/src/lib.rt").read_bytes())
    run("biginsert","--literal-pathspecs","add","--",name)
    after = index.read_bytes()
    print("SOURCE",len(before),"index bytes before insertion and",len(after),"after")
    compare("empty",b"DIRC\0\0\0\2"+bytes(4)+hashlib.sha1(b"DIRC\0\0\0\2"+bytes(4)).digest(),0)
    from bigindex.cli import encode
    oid = bytes(range(20))
    paths = [(b"f%03d"%i,oid) for i in range(257)]
    compare("limit",encode(paths[:256]),256)
    index = repo/".git/index"
    index.write_bytes(encode(paths))
    run("bigtree","write-tree","--missing-ok",status=128)
    index.write_bytes(after[:-1]+bytes([after[-1]^1]))
    run("bigtree","write-tree","--missing-ok",status=128)
    try:
        cli.group({b"a":oid.hex().encode(),b"a/b":oid.hex().encode()})
    except ValueError:
        pass
    else:
        raise AssertionError("accepted path conflict")
    print("PASS 257 entries, damaged checksum and file-directory conflict refused")
    compare("original",before,2349,root)
    compare("inserted",after,2350,"d03f27217530b3b5cc6cc5c51ce13a7cf3ed8b0d")
    print("PASS separate empty stores match on every tree frame and recursive listing")
