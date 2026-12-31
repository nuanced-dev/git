"""Compare complete v2 indexes with compiled Git in a temporary repository."""
import os
import sys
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


driver = Path("emit.py").resolve()


def compare(label, rows):
    os.environ["GIT_INDEX_FILE"] = str(reference)
    if reference.exists():
        reference.unlink()
    if rows:
        data = b"".join(b"100644 "+i.hex().encode()+b"\t"+p+b"\0" for i,p in rows)
        run(git,"update-index","-z","--index-info",data=data)
    else:
        run(git,"update-index","--add","--cacheinfo","100644,"+ids[0].hex()+",seed")
        run(git,"update-index","--force-remove","seed")
    expected = reference.read_bytes()
    data = packet(rows)
    actual = run(sys.executable,driver,data=data)
    assert actual == expected, (label,len(actual),len(expected))
    marker = bytes(range(20))
    assert run(candidate,data=marker+data) == expected[:-20]+marker
    listing = run(git,"ls-files","--stage","-z")
    tree = run(git,"write-tree")
    emitted.write_bytes(actual)
    os.environ["GIT_INDEX_FILE"] = str(emitted)
    assert run(git,"ls-files","--stage","-z") == listing
    assert run(git,"write-tree") == tree
    print(f"{label:14} {len(rows):3} entries  {len(actual):6} bytes  tree {tree[:12].decode()}")


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    os.environ["GIT_INDEX_VERSION"] = "2"
    run(git,"init","-q","--object-format=sha1")
    reference = Path(tmp)/"reference"
    emitted = Path(tmp)/"emitted"
    ids = [bytes.fromhex(run(git,"hash-object","-w","--stdin",data=bytes([j])).decode())
           for j in range(8)]
    names = sorted([b"x"*n for n in range(1,9)]+[b"d/\xff\n\t",b"d.a",b"d0",b"\xff",b"\x80",b"z"])
    rows = [(ids[k%8],p) for k,p in enumerate(names)]
    compare("empty",[])
    compare("single",rows[:1])
    compare("raw names",rows)
    many = [(ids[k%8],b"%03d"%k) for k in range(128)]
    compare("count limit",many)
    longest = [(i,b"/".join([p+b"x"*252]+[b"a"*255]*14+[b"b"*254])) for i,p in many]
    compare("maximum",longest)
    print("PASS 5 complete files and 5 supplied trailer probes")
    print("PASS Git stage listings and write-tree IDs agree")
    for bad in [rows[::-1],rows+[rows[-1]],many+[(ids[0],b"128")],
                [(ids[0],p) for p in [b"a",b"a.c",b"a/b"]],[(ids[0],b".git/x")]]:
        run(sys.executable,driver,data=packet(bad),status=2)
    run(sys.executable,driver,data=packet(rows)[:-1],status=2)
    run(sys.executable,driver,data=packet(longest)+b"x",status=2)
    assert not Path(".git/index").exists()
    print("PASS 7 rejections with empty stdout and no default index")
