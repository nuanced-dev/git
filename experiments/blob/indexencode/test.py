"""Compare exact index entries with compiled Git in a temporary repository."""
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


reader = Path("reader").resolve()


def encode(oid, path, status=0):
    return run(candidate, data=bytes([len(oid)])+oid+path, status=status)


longest = b"/".join([b"a"*255]*15+[b"b"*254])
names = [b"x"*n for n in range(1,9)] + [
    b"dir/\xff\t\n", b".gitignore", b"z"*255, b"d/"+b"y"*254, longest]
suffix = bytes(range(256))
with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    os.environ["GIT_INDEX_VERSION"] = "2"
    run(git, "init", "-q", "--object-format=sha1")
    index = Path(".git/index")
    pads = set()
    for name in names:
        if index.exists():
            index.unlink()
        text = run(git, "hash-object", "-w", "--stdin", data=name).strip()
        oid = bytes.fromhex(text.decode())
        run(git, "update-index", "-z", "--index-info", data=b"100644 "+text+b"\t"+name+b"\0")
        data = index.read_bytes()
        assert data[:12] == b"DIRC\0\0\0\2\0\0\0\1"
        entry = encode(oid,name)
        assert entry == data[12:-20]
        assert run(reader, data=entry+suffix) == oid+name+b"\0"+suffix
        pad = len(entry)-62-len(name)
        pads.add(pad)
        if len(name) in (1,2,3,255,256,4094):
            print("%4d path bytes   %d zero bytes   %4d entry bytes" % (len(name),pad,len(entry)))
    assert pads == set(range(1,9))
    print("PASS 13 Git records across all eight alignments")
    print("PASS reader recovered each ID, name and 256-byte suffix")
    index.unlink()
    run(git, "update-index", "-z", "--index-info", data=b"100644 "+text+b"\t"+longest+b"b\0")
    assert index.read_bytes()[72:74] == b"\x0f\xff"
    print("PASS Git uses the excluded 4095-byte length sentinel")

for width in (0,1,19,21,255):
    encode(bytes(width),b"file",2)
for path in (b"",b"/",b"a/",b"a//b",b".",b"d/..",b".git/x",b"a/.git",
             b"a\0b",b"a"*256,b"a/"*16+b"b",longest+b"b"):
    encode(bytes(20),path,2)
print("PASS 5 ID widths and 12 invalid or unsupported paths rejected")
