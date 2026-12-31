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
root = b"d7e2f97d5415c4f43fcaa9e022a4cbfb16b4e983"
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
    for row in git("ls-tree","-rlz",root).split(b"\0")[:-1]:
        info,path = row.split(b"\t",1)
        size = int(info.split()[-1])
        if size>99999:
            paths.append((size,path))
    assert len(paths)==154
    total = 0
    for size,path in sorted(paths,reverse=True):
        body = compare(root+b":"+path)
        assert len(body)==size
        total += size
        print("MATCH",path.decode(),size,hashlib.sha256(body).hexdigest())
    print("PASS all 154 oversized files matched Git",total,"bytes")
    rng = random.Random(229)
    for size in (0,9999,10000,99999,100000,100001,999999,1000000,1000001,9999999,10000000):
        body = rng.randbytes(size)
        oid = git("hash-object","-w","--stdin",data=body).strip()
        tree = git("mktree","-z",data=b"100644 blob "+oid+b"\tfile\0").strip()
        request = tree+b":file"
        if size==10000000:
            assert git("cat-file","blob",request)==body
            refuse(request)
            break
        assert compare(request)==body
        if size==1000000:
            saved = request
            leaf = Path(".git/objects")/oid[:2].decode()/oid[2:].decode()
    print("PASS 10 binary sizes through 9999999 bytes, 10000000 refused")
    for size in (100000,1000000):
        body = b"x"*size
        head = b"blob "+str(size).encode()+b"\0"
        raw = head+body
        for i in range(len(head)):
            reject(packet(raw[:i]+bytes([raw[i]^1])+raw[i+1:]))
        for bad in (b"blob 0"+raw[5:],raw[:-1],raw+b"x",b"tree"+raw[4:]):
            reject(packet(bad))
        good = packet(raw)
        for i in (0,40,81):
            reject(good[:i]+bytes([good[i]^1])+good[i+1:])
    print("PASS 33 malformed frames and six identity changes refused")
    compressed = leaf.read_bytes()
    raw = zlib.decompress(compressed)
    leaf.unlink()
    refuse(saved)
    for damaged in (compressed[:-1],compressed+b"x",compressed*2,
                    zlib.compress(raw[:-1]+bytes([raw[-1]^1])),
                    zlib.compress(bytes(10000013)),bytes(10100001)):
        leaf.write_bytes(damaged)
        refuse(saved)
    print("PASS seven loose object failures produced no partial output")
