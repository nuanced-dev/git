"""Stage the actual decoder package and replace one file in disposable repositories."""
import hashlib
import zlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile

writer = Path("write.py").resolve()
driver = writer.parent.parent/"largeadd/add.py"
tree = "411c67b884274da4d2c5e27aa34fe3b852918eab:blob/trees"
for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]
os.environ.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null",
                  GIT_INDEX_VERSION="2", GIT_EXEC_PATH="/git")
isolated = dict(os.environ, PATH="/nonexistent")
del isolated["GIT_EXEC_PATH"]


def git(where, *args):
    return subprocess.run(["/git/git",*args],cwd=where,check=True,
                          capture_output=True,timeout=30).stdout


def invoke(path, status):
    result = subprocess.run([sys.executable,"-B",driver,"add","--",path],
                            cwd=repo,capture_output=True,env=isolated,timeout=60)
    assert result.returncode==status and not result.stdout,(path,result.stderr)


def stage(path, data):
    for folder in (repo,oracle):
        file = folder/path
        file.parent.mkdir(parents=True,exist_ok=True)
        file.write_bytes(data)
        file.chmod(0o644)
    git(oracle,"add","--",path)
    invoke(path,0)
    listing = git(repo,"ls-files","-s","-z")
    assert listing==git(oracle,"ls-files","-s","-z")
    assert git(repo,"cat-file","blob",":"+path)==data
    return listing.split(b"\0")[:-1]



def candidate(status):
    index = repo/".git/index"
    before = index.read_bytes()
    result = subprocess.run([sys.executable,"-B",writer,"write-tree"],cwd=repo,
                            capture_output=True,env=isolated,timeout=90)
    assert index.read_bytes()==before
    assert result.returncode==status,(result.returncode,result.stderr)
    if status:
        assert not result.stdout
    return result.stdout


def compare_tree():
    actual = candidate(0)
    assert actual==git(oracle,"write-tree")
    oid = actual.strip().decode()
    listing = git(repo,"ls-tree","-rtz",oid)
    assert listing==git(oracle,"ls-tree","-rtz",oid)
    ids = [oid]+[row.split(b" ",2)[2].split(b"\t")[0].decode()
                 for row in listing.split(b"\0")[:-1] if b" tree " in row[:15]]
    for name in ids:
        assert git(repo,"cat-file","tree",name)==git(oracle,"cat-file","tree",name)
    print("candidate write-tree",oid,len(ids),"tree bodies matched")
    return oid


def reject_frame(raw,swap=False):
    oid=hashlib.sha1(raw).digest()
    text=oid.hex().encode()
    name=text[:2]+b"/"+text[2:]
    staged=bytes([oid[0]^1])+oid[1:] if swap else oid
    result=subprocess.run([writer.parent/"candidate"],input=staged+name+text+raw,capture_output=True)
    assert result.returncode==2 and not result.stdout


reject_frame(b"tree 0\0")
reject_frame(b"blob 10000\0"+b"x"*9999)
reject_frame(b"blob 10000\0"+b"x"*10000,True)
print("PASS wrong type, wrong length and swapped raw ID refused")


with tempfile.TemporaryDirectory() as tmp:
    source,repo,oracle = (Path(tmp)/x for x in ("source","candidate","oracle"))
    for directory in (source,repo,oracle):
        directory.mkdir()
        git(directory,"init","-q","--template=","--object-format=sha1")
    subprocess.run(["/git/git","unpack-objects","-q"],cwd=source,
                   stdin=sys.stdin.buffer,check=True)
    paths = git(source,"ls-tree","-rz","--name-only",tree).split(b"\0")[:-1]
    assert len(paths)==14
    for name in reversed(paths):
        path = name.decode()
        data = git(source,"cat-file","blob",tree+"/"+path)
        before = stage(path,data)
        print("STAGE",path,len(data))
    initial = compare_tree()
    assert initial==git(source,"rev-parse",tree).strip().decode()
    print("PASS all 14 staged entries match Git")
    print("Original tree",initial)
    path = "src/lib.rt"
    original = (repo/path).read_bytes()
    assert len(original)==11268
    edit = original+b"\n// local edit\n"
    print("candidate add -- src/lib.rt")
    after = stage(path,edit)
    diff = set(after)-set(before)
    assert len(diff)==1 and len(after)==len(before)
    print(next(iter(diff)).decode())
    objects = repo/".git/objects"
    oid = git(repo,"rev-parse",":"+path).strip().decode()
    target = objects/oid[:2]/oid[2:]
    saved = target.read_bytes()
    target.unlink()
    prior = set(objects.rglob("*"))
    candidate(2)
    raw = zlib.decompress(saved)
    for bad in (saved[:-1],zlib.compress(raw[:-1]+b"!")):
        target.write_bytes(bad)
        candidate(2)
        target.unlink()
    assert prior==set(objects.rglob("*"))
    target.write_bytes(saved)
    print("PASS missing, truncated and edited blobs stopped tree publication")
    changed = compare_tree()
    assert changed!=initial
    print("Edited tree",changed)
    print("PASS Git read back 11283 bytes, 13 other entries unchanged")
    assert stage(path,edit)==after
    assert stage(path,original)==before and compare_tree()==initial
    print("PASS repeat and restore reproduce the original tree")
    for size in (0,9999,10000,65536,99999):
        stage("binary",bytes(range(256))*(size//256)+bytes(range(size%256)))
        compare_tree()
    print("PASS five binary boundaries through 99999 bytes")
    index = repo/".git/index"
    saved = index.read_bytes()
    target = repo/path
    target.write_bytes(b"x"*100000)
    invoke(path,2)
    target.write_bytes(edit)
    target.chmod(0o755)
    invoke(path,2)
    target.unlink()
    target.symlink_to("../binary")
    invoke(path,2)
    invoke("../outside",2)
    invoke(".git/index",2)
    target.unlink()
    target.write_bytes(edit)
    lock = repo/".git/index.lock"
    lock.write_bytes(b"held")
    invoke(path,2)
    assert lock.read_bytes()==b"held" and saved==index.read_bytes()
    lock.unlink()
    print("PASS size, mode, symlink, traversal, metadata and lock refusals")
    git(repo,"fsck","--strict","--no-dangling")
    print("PASS strict fsck")
