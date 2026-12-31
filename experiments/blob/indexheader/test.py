"""Compare exact index headers with compiled Git in a temporary repository."""
import os
from pathlib import Path
import subprocess
import tempfile

git = "/git/git"
candidate = Path("candidate").resolve()
for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]


def run(*args, data=b"", status=0):
    p = subprocess.run(args, input=data, capture_output=True, timeout=30)
    assert p.returncode == status, (args,p.returncode,p.stderr[:150])
    if status:
        assert not p.stdout
    return p.stdout


def check(n, header):
    assert header == b"DIRC\0\0\0\2"+n.to_bytes(4,"big")
    count = n.to_bytes(4,"little")
    assert run(candidate,data=b"\0"+count) == header
    assert run(candidate,data=b"\1"+header) == count


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    os.environ["GIT_INDEX_VERSION"] = "2"
    run(git,"init","-q","--object-format=sha1")
    index = Path(".git/index")
    blob = run(git,"hash-object","-w","--stdin",data=b"content").strip()
    run(git,"read-tree","--empty")
    previous = 0
    for n in (0,1,255,256,257,65535,65536):
        if n:
            data = b"".join(b"100644 "+blob+b"\tf%05d\n"%i for i in range(previous,n))
            run(git,"update-index","--index-info",data=data)
        previous = n
        header = index.read_bytes()[:12]
        paths = run(git,"ls-files","-z")
        assert paths.count(b"\0") == n
        check(n,header)
        print("  %5d entries    %s" % (n,header.hex(" ")))
    print("PASS seven Git indexes match ls-files counts and exact headers")
    run(git,"read-tree","--empty")
    stages = b"".join(b"100644 "+blob+b" %d\tconflict\n"%i for i in (1,2,3))
    run(git,"update-index","--index-info",data=stages)
    assert run(git,"ls-files","-z") == b"conflict\0"*3
    check(3,index.read_bytes()[:12])
    print("PASS one conflicted path occupies three index entries")
    run(git,"read-tree","--empty")
    run(git,"update-index","--add","--cacheinfo",b"100644,"+blob+b",file")
    run(git,"update-index","--skip-worktree","file")
    for version in (3,4):
        if version == 4:
            run(git,"update-index","--index-version=4")
        header = index.read_bytes()[:12]
        assert int.from_bytes(header[4:8],"big") == version
        assert run(git,"ls-files","-z") == b"file\0"
        run(candidate,data=b"\1"+header,status=2)
    print("PASS Git reads version 3 and 4 fixtures excluded by the codec")

for n in (0xffffff,0x1000000,0x1020304,0x7fffffff,0x80000000,0xffffffff):
    check(n,b"DIRC\0\0\0\2"+n.to_bytes(4,"big"))
print("PASS six synthetic counts through 4294967295")
good = b"DIRC\0\0\0\2"+bytes(4)
for i in range(8):
    broken = bytearray(good)
    broken[i] ^= 1
    run(candidate,data=b"\1"+broken,status=2)
for i in range(12):
    run(candidate,data=b"\1"+good[:i],status=2)
for packet in (b"",b"\2"+good,b"\1"+good+b"\0",b"\0"+bytes(3),b"\0"+bytes(5)):
    run(candidate,data=packet,status=2)
print("PASS eight prefix changes, 12 truncations and five packet rejections")
