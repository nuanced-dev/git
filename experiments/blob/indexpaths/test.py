"""Compare ordered index sequences with compiled Git in a temporary repository."""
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


def packet(rows):
    return b"".join(i+len(p).to_bytes(2,"big")+p for i,p in rows)


def oracle(rows):
    if index.exists():
        index.unlink()
    run(git,"read-tree","--empty")
    if rows:
        data = b"".join(b"100644 "+i.hex().encode()+b"\t"+p+b"\0" for i,p in rows)
        run(git,"update-index","-z","--index-info",data=data)
    raw = index.read_bytes()
    assert raw[:8] == b"DIRC\0\0\0\2"
    paths = run(git,"ls-files","-z").split(b"\0")[:-1]
    assert paths == sorted({p for _,p in rows})
    assert int.from_bytes(raw[8:12],"big") == len(paths)
    end = 12+sum(((62+len(p))//8+1)*8 for p in paths)
    ext = raw[end:-20]
    assert not ext or (ext[:4] == b"TREE" and int.from_bytes(ext[4:8],"big") == len(ext)-8)
    return raw[12:end]


def compare(label, rows):
    actual = run(candidate,data=packet(rows))
    expected = oracle(rows)
    assert actual == expected, (label,len(actual),len(expected))
    print(f"{label:14} {len(rows):3} entries  {len(actual):6} bytes")
    return actual


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    os.environ["GIT_INDEX_VERSION"] = "2"
    run(git,"init","-q","--object-format=sha1")
    index = Path(".git/index")
    ids = [bytes.fromhex(run(git,"hash-object","-w","--stdin",data=bytes([j])).decode())
           for j in range(8)]
    names = sorted([b"x"*n for n in range(1,9)]+[b"d/\xff\n\t",b"d.a",b"d0",b"\xff",b"\x80",b"z"])
    rows = [(ids[k%8],p) for k,p in enumerate(names)]
    compare("empty",[])
    compare("single",rows[:1])
    normal = compare("raw names",rows)
    many = [(ids[k%8],b"%03d"%k) for k in range(128)]
    compare("count limit",many)
    longest = [(i,b"/".join([p+b"x"*252]+[b"a"*255]*14+[b"b"*254])) for i,p in many]
    assert len(compare("maximum",longest)) == 532480
    print("PASS 5 Git record regions, including 128 paths of 4094 bytes")
    assert oracle(rows[::-1]) == normal
    assert oracle(rows+[rows[-1]]) == normal
    print("PASS Git sorts and coalesces inputs outside the writer profile")
    for bad in [rows[::-1],rows+[rows[-1]],rows+[(ids[0],rows[-1][1])],
                many+[(ids[0],b"128")],many[:-1]+[(ids[0],b"bad/..")],
                [(ids[1],b".git/x")],[(ids[2],b"")],[(ids[0],longest[0][1]+b"x")]]:
        run(candidate,data=packet(bad),status=2)
    run(candidate,data=packet(rows)[:-1],status=2)
    print("PASS 8 invalid sequences and a truncated packet rejected")
    compare("siblings",[(ids[0],p) for p in [b"a.c",b"a/b",b"a/bb",b"a/d",b"aa"]])

    def conflict(prefix, gap, child):
        before = [(ids[0],p) for p in [prefix]+gap]
        full = before+[(ids[1],child)]
        assert full == sorted(full,key=lambda r:r[1])
        assert child.startswith(prefix+b"/")
        oracle(before)
        original = index.read_bytes()
        run(git,"update-index","--add","--cacheinfo",b"100644,"+ids[1].hex().encode()+b","+child,status=128)
        assert index.read_bytes() == original
        run(candidate,data=packet(full),status=2)
        run(git,"update-index","-z","--index-info",data=b"100644 "+ids[1].hex().encode()+b"\t"+child+b"\0")
        assert run(git,"ls-files","-z").split(b"\0")[:-1] == gap+[child]
        print(f"gap {len(gap):3}   Git refused --cacheinfo   writer rejected   --index-info replaced")

    conflict(b"a",[],b"a/b")
    conflict(b"a",[b"a.c"],b"a/b")
    conflict(b"docs",[b"docs-internal/README.md"],b"docs/requirements.txt")
    conflict(b"d/\xff",[b"d/\xff."],b"d/\xff/x")
    conflict(b"a",[b"a.%03d"%k for k in range(126)],b"a/b/c")
    print("PASS 5 conflicts including first and last of 128 entries")
