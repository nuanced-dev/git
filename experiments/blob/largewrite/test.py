"""Use the real experiments subtree and independent boundary blobs."""
import hashlib
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import zlib

here = Path.cwd()
root = b"411c67b884274da4d2c5e27aa34fe3b852918eab"
for k in list(os.environ):
    if k.startswith("GIT_"):
        del os.environ[k]
os.environ.update(GIT_EXEC_PATH="/git",GIT_CONFIG_GLOBAL="/dev/null",GIT_CONFIG_NOSYSTEM="1")
isolated = {**os.environ,"PATH":"/nonexistent"}
isolated.pop("GIT_EXEC_PATH")


def git(*args,data=b""):
    return subprocess.run(["/git/git",*args],input=data,capture_output=True,check=True).stdout



sys.path.insert(0,str(here.parent))
from largeblob.cli import blob


def run(body):
    return subprocess.run([sys.executable,"-B",here/"cli.py","--git-dir","dest/.git",
                           "hash-object","-w","--stdin"], input=body,
                          env=isolated,capture_output=True,timeout=60)


def check(body):
    expected = git("-C","oracle","hash-object","-w","--stdin",data=body)
    result = run(body)
    assert result.returncode==0 and result.stdout==expected
    oid = expected.strip()
    assert git("-C","dest","cat-file","blob",oid)==body
    assert blob(objects,oid)==body
    file = objects/oid[:2].decode()/oid[2:].decode()
    reference = Path("oracle/.git/objects")/file.parent.name/file.name
    assert zlib.decompress(file.read_bytes())==zlib.decompress(reference.read_bytes())
    before = file.stat().st_ino
    again = run(body)
    assert again.returncode==0 and again.stdout==expected and file.stat().st_ino==before
    return oid


def refuse(body):
    result = run(body)
    assert result.returncode==2 and not result.stdout


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    git("init","-q","--template=","--object-format=sha1")
    subprocess.run(["/git/git","unpack-objects","-q"],stdin=sys.stdin.buffer,check=True)
    git("fsck","--strict","--no-dangling",root)
    print("PASS strict fsck",root.decode())
    paths = []
    for row in git("ls-tree","-rlz",root,"blob").split(b"\0")[:-1]:
        info,path = row.split(b"\t",1)
        if not path.startswith(b"blob/evidence/") and int(info.split()[-1])>9999:
            paths.append(path)
    assert len(paths)==23

    for name in ("oracle","dest"):
        git("init","-q","--template=","--object-format=sha1",name)
    objects = Path("dest/.git/objects")
    for path in paths:
        data = git("cat-file","blob",root+b":"+path)
        oid = check(data)
        assert git("rev-parse",root+b":"+path).strip()==oid
        print("MATCH",path.decode(),len(data),oid.decode())
    print("PASS all 23 source blobs written and read back twice by independent readers")
    original = git("cat-file","blob",root+b":blob/trees/src/lib.rt")
    edited = original + b"\n// local edit\n"
    assert check(edited)!=git("hash-object","--stdin",data=original).strip()
    print("PASS edited decoder matches Git under a new ID")
    rng = random.Random(143)
    sizes = (0,1,3,9,10,99,100,999,1000,9999,10000,10001,19999,20000,65535,65536,99998,99999)
    for n in sizes:
        check(b"abc" if n==3 else bytes(rng.getrandbits(8) for _ in range(n)))
    git("-C","dest","fsck","--strict","--no-dangling")
    print("PASS 18 boundary and binary cases through 99999 bytes, strict fsck")
    before=set(objects.rglob("*"))
    refuse(b"x"*100000)
    assert before==set(objects.rglob("*"))
    print("PASS oversized input refused before installation")
    oid=git("hash-object","--stdin",data=edited).strip().decode()
    file=objects/oid[:2]/oid[2:]
    saved=file.read_bytes()
    file.unlink()
    for bad in (zlib.compress(b"blob 1\0x"),saved[:-1],saved+b"x"):
        file.write_bytes(bad)
        refuse(edited)
        assert file.read_bytes()==bad
        file.unlink()
    file.symlink_to("absent")
    refuse(edited)
    assert file.is_symlink() and not (file.parent/"absent").exists()
    assert not list(objects.rglob("tmp_blob_*"))
    print("PASS conflicts, truncation, trailing bytes and symlink left untouched")
