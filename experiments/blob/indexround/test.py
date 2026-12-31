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


def check(oid, path, suffix):
    packet = oid+len(path).to_bytes(2,"big")+path+suffix
    assert run(candidate,data=packet) == oid+path+b"\0"+suffix


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    os.environ["GIT_INDEX_VERSION"] = "2"
    run(git,"init","-q","--object-format=sha1")
    names = [b"x"*n for n in range(1,9)]+[b"d/\xff\t\n", b"d.a", b"d0", b"y/"+b"a"*254]
    rows = []
    for p in names:
        text = run(git,"hash-object","-w","--stdin",data=p).strip()
        rows.append(b"100644 "+text+b"\t"+p+b"\0")
    run(git,"update-index","-z","--index-info",data=b"".join(rows))
    for state in ("staged","cache tree"):
        if state == "cache tree":
            run(git,"write-tree")
        raw = Path(".git/index").read_bytes()
        assert raw[:12] == b"DIRC\0\0\0\2"+len(rows).to_bytes(4,"big")
        assert run(git,"ls-files","--stage","-z") == b"".join(
            r.replace(b"\t",b" 0\t",1) for r in sorted(rows,key=lambda r:r.split(b"\t",1)[1]))
        offset = 12
        for r in sorted(rows,key=lambda r:r.split(b"\t",1)[1]):
            p = r[48:-1]
            oid = bytes.fromhex(r[7:47].decode())
            end = offset+((62+len(p))//8+1)*8
            check(oid,p,raw[end:])
            assert raw[offset+40:offset+60] == oid and raw[offset+62:offset+62+len(p)] == p
            offset = end
        if state == "cache tree":
            assert raw[offset:offset+4] == b"TREE"
        print(f"{state:12} {len(rows)} entries   {len(raw)-offset:4} bytes after last entry")
    print("PASS 24 Git suffixes, including extension and checksum")

longest = b"/".join([b"a"*255]*15+[b"b"*254])
for suffix in (b"",bytes(range(256)),bytes(4096),b"DIRC\0"*1000):
    for p in (b"a",b"ab",longest):
        check(bytes(range(20)),p,suffix)
print("PASS 12 synthetic tails, including empty and arbitrary binary")
for p in (b"",b".git",b"x/..",b"x//y",b"a\0b",longest+b"b"):
    run(candidate,data=bytes(20)+len(p).to_bytes(2,"big")+p+b"tail",status=2)
print("PASS 6 excluded paths rejected")
