"""Compare with independent Git indexes and object stores."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]
os.environ.update(GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL="/dev/null",GIT_INDEX_VERSION="2")
driver = Path("nested.py").resolve()
binary = driver.with_name("candidate")


def call(root,*args,data=b"",status=0):
    p = subprocess.run(args,cwd=root,input=data,capture_output=True,timeout=30)
    assert p.returncode == status, (args,p.returncode,p.stderr[:200])
    if status:
        assert not p.stdout
    return p.stdout


def git(root,*args,data=b""):
    return call(root,"/git/git",*args,data=data)


def invoke(status):
    old = index.read_bytes()
    result = call(repo,sys.executable,driver,"write-tree",status=status)
    assert old == index.read_bytes()
    return result


def stage(entries):
    packet = b"".join(b"100644 "+oid+b"\t"+name+b"\0" for name,oid in entries)
    for root in (repo,oracle):
        (root/".git/index").unlink(missing_ok=True)
        if not entries:
            git(root,"read-tree","--empty")
            continue
        git(root,"update-index","-z","--index-info",data=packet)


def compare(label,entries):
    stage(entries)
    expected = git(oracle,"write-tree")
    result = invoke(0)
    assert expected == result
    body = git(repo,"cat-file","tree",result.strip())
    assert body == git(oracle,"cat-file","tree",expected.strip())
    assert invoke(0) == result
    listing = git(repo,"ls-tree","-rtz",result.strip())
    assert listing == git(oracle,"ls-tree","-rtz",expected.strip())
    subtrees = 0
    for row in listing.split(b"\0")[:-1]:
        mode,kind,oid = row.partition(b"\t")[0].split()
        if kind == b"tree":
            subtrees += 1
            assert git(repo,"cat-file","tree",oid) == git(oracle,"cat-file","tree",oid)
    print(f"{label:12} {subtrees:2} subtrees {len(body):4} bytes  root {result[:12].decode()}")
    return result.strip()


with tempfile.TemporaryDirectory() as tmp:
    repo,oracle = Path(tmp)/"candidate",Path(tmp)/"oracle"
    index = repo/".git/index"
    for root in (repo,oracle):
        root.mkdir()
        git(root,"init","-q","--object-format=sha1")
        a,b = [git(root,"hash-object","-w","--stdin",data=x).strip() for x in (b"a",bytes(range(256)))]
    empty = compare("empty",[])
    compare("flat",[(b"file",a)])
    peers = [(b"a.c",a),(b"a0",b),(b"ab",a),(b"a/b/c",b),(b"a/b.c",a)]
    first = compare("neighbors",peers+[(b"a/z",a)])
    assert first != compare("changed",peers+[(b"a/z",b)])
    compare("binary",[(b"\xff/\t\n",b),(b"\xff.",a),(b"\x80/\xfe",a)])
    compare("depth 16",[(b"d/"*15+b"leaf",a)])
    compare("128 files",[(b"d/%03d"%i,b) for i in range(128)])
    long = [(b"a%02d"%i+b"x"*252,b) for i in range(35)]
    compare("limit",long+[(b"z"*67+b"/file",a)])
    print("PASS 8 Git root IDs, recursive listings, all tree bodies and retries")
    for entries in ([(b"d/"*16+b"x",a)],long+[(b"z"*68+b"/file",a)],
                    [(b"d/missing",b"1"*40)],[(b"d/wrong",empty)]):
        stage(entries)
        invoke(2)
    index.write_bytes(index.read_bytes()[:-1]+b"extra")
    invoke(2)
    print("PASS depth 17, oversized tree, missing blob, wrong type and corrupt index refused")
    def row(d,name):
        return bytes([d,len(name)])+bytes(20)+name
    for packet in (row(1,b"a")+row(0,b"a.c"),row(2,b"x"),row(0,b"x/x"),row(0,b"x\0"),
                   row(0,b"x")*2,row(0,b"z")+row(0,b"a"),row(1,b"a")[:-1],row(0,b"")):
        call(repo,binary,data=packet,status=2)
    print("PASS 8 bad level packets refused, including wrong directory order")
