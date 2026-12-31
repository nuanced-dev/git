"""Compare ordered record sequences with compiled Git in a temporary repository."""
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


def header(n):
    return b"DIRC\0\0\0\2"+n.to_bytes(4,"big")


def entry(path):
    fixed = bytes(24)+bytes.fromhex("000081a4")+bytes(12)+bytes(range(20))
    row = fixed+len(path).to_bytes(2,"big")+path
    return row+bytes(8-len(row)%8)


def compare(names):
    data = Path(".git/index").read_bytes()
    paths = run(git,"ls-files","-z")
    assert paths == b"".join(n+b"\0" for n in sorted(names))
    count = paths.count(0)
    assert data[:12] == header(count)
    offset = 12
    for name in sorted(names):
        assert data[offset+62:offset+62+len(name)] == name
        offset += ((62+len(name))//8 + 1)*8
    assert len(data) >= offset+20
    assert parse(data) == count.to_bytes(4,"big")+data[offset:]
    print("  %3d entries     %5d record bytes    %3d bytes left" %
          (count,offset-12,len(data)-offset))
    return data, offset


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    os.environ["GIT_INDEX_VERSION"] = "2"
    run(git,"init","-q","--object-format=sha1")
    blob = run(git,"hash-object","-w","--stdin",data=b"data").strip()
    run(git,"read-tree","--empty")
    compare([])
    names = [b"a.c",b"a/file",b"a0",b"aa",b"aaa",b"tab\t\n",b"\x7f",b"\x80",b"\xff"]
    names += [b"p%03d"%i for i in range(120)]
    previous = 0
    for n in (1,9,128,129):
        rows = b"".join(b"100644 "+blob+b"\t"+name+b"\0"
                        for name in reversed(names[previous:n]))
        run(git,"update-index","-z","--index-info",data=rows)
        previous = n
        if n == 129:
            assert run(git,"ls-files","-z").count(0) == 129
            parse(Path(".git/index").read_bytes(),2)
        else:
            data, end = compare(names[:n])
            if n == 9:
                run(git,"write-tree")
                cached, offset = compare(names[:n])
                assert cached[offset:].startswith(b"TREE")
    print("PASS five Git snapshots including TREE extension and 128 entries")
    print("PASS Git accepts 129 entries outside the bounded profile")
    parse(data[:end-1],2)
    assert parse(data[:end]) == (128).to_bytes(4,"big")
    assert parse(data[:end]+bytes(range(256)))[4:] == bytes(range(256))

a, b, c = entry(b"a.c"),entry(b"a/file"),entry(b"a0")
assert parse(header(3)+a+b+c) == bytes([0,0,0,3])
assert parse(header(2)+a+b+c) == bytes([0,0,0,2])+c
assert parse(header(0)+a) == bytes(4)+a
print("PASS short declarations preserve extra records as suffix bytes")
for records in ((a,a), (b,a), (a,c,b), (a,b,b), (a,b,a),
                (entry(b"\xff"),entry(b"\x80")), (entry(b"aa"),entry(b"a"))):
    parse(header(len(records))+b"".join(records),2)
print("PASS seven duplicate or descending sequences rejected")
for malformed in (header(3)+a+b,header(2)+a+b[:-1],header(0xffffffff),header(0)[:-1],
                  b"BAD!"+header(0)[4:],b"DIRC\0\0\0\4"+bytes(4),header(2)+a+b[:-1]+b"x"):
    parse(malformed,2)
print("PASS malformed headers, missing records and damaged final padding rejected")
