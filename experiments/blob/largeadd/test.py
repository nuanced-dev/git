"""Stage the actual decoder package and replace one file in disposable repositories."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

driver = Path("add.py").resolve()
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


def compare_tree():
    actual = git(repo,"write-tree")
    assert actual==git(oracle,"write-tree")
    return actual.strip().decode()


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
