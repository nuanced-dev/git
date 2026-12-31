import os
import shutil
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
        if raw.startswith(b"blob "):
            continue
        assert raw.startswith(b"tree ") and hashlib.sha1(raw).hexdigest()==oid
        result[oid] = raw
    return result


def compare(label,data,count,expected=None):
    global repo
    repo = base/(label+"-candidate")
    init(repo)
    index = repo/".git/index"
    index.write_bytes(data)
    ids = [line[7:47].decode() for line in git("ls-files","-sz").split(b"\0")[:-1]]
    assert len(ids)==count
    def copy_blobs():
        for oid in set(ids):
            rel = Path(".git/objects")/oid[:2]/oid[2:]
            (repo/rel).parent.mkdir(exist_ok=True)
            shutil.copyfile(base/"source"/rel,repo/rel)
    copy_blobs()
    if ids:
        late = repo/".git/objects"/ids[-1][:2]/ids[-1][2:]
        saved = late.rename(base/"saved")
        missing = base/(label+"-missing-git")
        shutil.copytree(repo,missing)
        r = subprocess.run(["/git/git","write-tree"],cwd=missing,capture_output=True)
        print("MISSING",label,"Git left",len(objects(missing)),"tree objects")
        assert r.returncode==128 and not r.stdout and ids[-1].encode() in r.stderr
        run("presenttree","write-tree",status=128)
        late.symlink_to(saved)
        run("presenttree","write-tree",status=128)
        late.unlink()
        saved.rename(late)
        assert index.read_bytes()==data
        print("PASS",label,"missing last ID refused by both, symlink refused by candidate")
    assert not objects(repo)
    result = run("presenttree","write-tree")
    assert index.read_bytes()==data
    actual = objects(repo)
    listing = git("ls-tree","-rz",result.strip())
    assert listing.count(b"\0")==count
    repo = base/(label+"-git")
    init(repo)
    (repo/".git/index").write_bytes(data)
    copy_blobs()
    assert git("write-tree")==result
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
    oid = b"a"*40
    row = oid+oid[:2]+b"/"+oid[2:]
    for bad in (row[:-1]+b"b",row[:42]+b"-"+row[43:],row.upper(),row*129,row[:-1]):
        assert subprocess.run([here/"candidate"],input=bad).returncode==2
    print("PASS wrong path, separator, uppercase, excess count and truncation refused")
    compare("original",before,2349,root)
    compare("inserted",after,2350,"d03f27217530b3b5cc6cc5c51ce13a7cf3ed8b0d")
    print("PASS separate blob-only stores match on every tree frame and recursive listing")
