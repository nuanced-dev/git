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


def candidate(request,script=here/"cli.py"):
    return subprocess.run([sys.executable,"-B",script,"--git-dir",".git","cat-file","blob",request],
                          env=isolated,capture_output=True,timeout=60)


def compare(request):
    expected = subprocess.run(["/git/git","cat-file","blob",request],capture_output=True)
    result = candidate(request)
    assert expected.returncode==result.returncode==0 and result.stdout==expected.stdout,request
    return result.stdout


def refuse(request,script=here/"cli.py"):
    result = candidate(request,script)
    assert result.returncode==128 and not result.stdout,request


def packet(raw):
    oid = hashlib.sha1(raw).hexdigest().encode()
    return oid+oid[:2]+b"/"+oid[2:]+oid+raw


def reject(data):
    result = subprocess.run([here/"candidate"],input=data,capture_output=True)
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
    refuse(root+b":blob/trees/src/lib.rt",here.parent/"treepath/cli.py")
    for path in paths:
        data = compare(root+b":"+path)
        print("MATCH",path.decode(),len(data),hashlib.sha256(data).hexdigest())
    print("PASS all 23 oversized repository files matched Git")
    compare(root+b":blob/checkoutall/src/lib.rt")
    compare(root+b":site/build.mjs")
    print("PASS small checkout source and site build script")
    rng = random.Random(142)
    for size in (0,1,9998,9999,10000,10001,19999,20000,65536,99998,99999,100000):
        body = bytes(rng.getrandbits(8) for _ in range(size))
        oid = git("hash-object","-w","--stdin",data=body).strip()
        tree = git("mktree","-z",data=b"100644 blob "+oid+b"\tfile\0").strip()
        request = tree+b":file"
        if size==100000:
            assert git("cat-file","blob",request)==body
            refuse(request)
            break
        assert compare(request)==body
        if size==10000:
            saved = request
            leaf = Path(".git/objects")/oid[:2].decode()/oid[2:].decode()
    print("PASS 11 binary boundaries through 99999 bytes, 100000 refused")
    body = b"x"*10000
    raw = b"blob 10000\0"+body
    for i in range(11):
        reject(packet(raw[:i]+bytes([raw[i]^1])+raw[i+1:]))
    for bad in (b"blob 09999\0"+body[:-1],raw[:-1],raw+b"x",b"tree"+raw[4:],b"blob 100000\0"+body*10):
        reject(packet(bad))
    print("PASS 16 malformed or unsupported frames with recomputed IDs refused")
    good = packet(raw)
    for i in (0,40,81):
        reject(good[:i]+bytes([good[i]^1])+good[i+1:])
    # The typed kernel only compares the supplied digest. A stale digest
    # can hide an edit until the host hashes the actual inflated bytes.
    stale = good[:-1]+bytes([good[-1]^1])
    assert subprocess.run([here/"candidate"],input=stale,capture_output=True,
                          check=True).stdout==stale[132:]
    print("PASS changed ID, path and digest refused")
    print("TRUST stale digest hides a same-length edit from the kernel alone")
    compressed = leaf.read_bytes()
    inflated = zlib.decompress(compressed)
    leaf.unlink()
    leaf.write_bytes(zlib.compress(inflated[:-1]+bytes([inflated[-1]^1])))
    refuse(saved)
    print("PASS host recomputed digest and refused final byte edit")
    leaf.unlink()
    refuse(saved)
    for damaged in (compressed[:-1],compressed+b"x",zlib.compress(raw),zlib.compress(raw*12),bytes(131073)):
        leaf.write_bytes(damaged)
        refuse(saved)
    print("PASS six loose object failures produced no partial output")
