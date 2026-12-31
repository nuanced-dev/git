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


def parse(data, status=0):
    return run(candidate, data=data, status=status)


def synthetic(name, flags=0):
    fixed = bytes(24)+bytes.fromhex("000081a4")+bytes(12)+bytes(range(20))
    raw = fixed + (len(name)|flags).to_bytes(2,"big") + name
    return raw + bytes(8-len(raw)%8)


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    os.environ["GIT_INDEX_VERSION"] = "2"
    run(git,"init","-q","--object-format=sha1")
    names = [b"x"*n for n in range(1,9)] + [b"dir/\xff\t\n", b".gitignore", b"z"*255]
    for name in names:
        file = Path(os.fsdecode(name))
        file.parent.mkdir(exist_ok=True)
        file.write_bytes(b"#"+name+b"\0")
    run(git,"add","--all")
    index = Path(".git/index")
    data = index.read_bytes()
    assert data[:12] == b"DIRC\0\0\0\2"+len(names).to_bytes(4,"big")
    rows = run(git,"ls-files","--stage","-z").split(b"\0")
    assert len(rows) == len(names)+1 and not rows[-1]
    remaining = data[12:]
    pads = set()
    for row, name in zip(rows,sorted(names)):
        fields, path = row.split(b"\t",1)
        mode, oid, stage = fields.split()
        assert (mode,path,stage) == (b"100644",name,b"0")
        pad = 8-(62+len(name))%8
        pads.add(pad)
        size = 62+len(name)+pad
        actual = parse(remaining)
        assert actual == bytes.fromhex(oid.decode())+path+b"\0"+remaining[size:]
        remaining = actual[21+len(path):]
        if len(name) in (1,2,3,255):
            print("  %3d path bytes   %d zero bytes   %3d entry bytes" % (len(name),pad,size))
    assert pads == set(range(1,9)) and len(remaining) >= 20
    print("PASS 11 Git entries, all eight alignments and exact remaining bytes")
    run(git,"update-index","--chmod=+x",".gitignore")
    parse(index.read_bytes()[12:],2)
    run(git,"read-tree","--empty")
    run(git,"update-index","--index-info",data=b"100644 "+oid+b" 2\tconflict\n")
    parse(index.read_bytes()[12:],2)
    print("PASS real executable and stage-two entries excluded")

longest = b"/".join([b"a"*255]*15+[b"b"*254])
assert len(longest) == 4094
suffix = bytes(range(256))
assert parse(synthetic(longest)+suffix) == bytes(range(20))+longest+b"\0"+suffix
parse(synthetic(longest+b"b"),2)
print("PASS 4094-byte path and arbitrary suffix, sentinel length rejected")
entry = synthetic(b"ab")
assert len(entry) == 72
for i in range(len(entry)):
    parse(entry[:i],2)
for i in range(64,72):
    changed = bytearray(entry)
    changed[i] = 1
    parse(changed,2)
print("PASS 72 truncations and eight nonzero padding positions rejected")
for flags in (0x1000,0x2000,0x3000,0x4000,0x8000):
    parse(synthetic(b"ab",flags),2)
for name in (b"",b"/x",b"x/",b"a//b",b".",b"x/..",b".git",b"a/.git/b",
             b"x/.git",b"n\0m",b"x"*256,b"d/"*16+b"x"):
    parse(synthetic(name),2)
print("PASS five flag combinations and 12 invalid or excluded paths rejected")
