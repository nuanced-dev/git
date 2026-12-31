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
driver = Path("flat.py").resolve()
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
    print(f"{label:12} {len(entries):3} paths {len(body):4} bytes  tree {result[:12].decode()}")
    return result.strip()


with tempfile.TemporaryDirectory() as tmp:
    repo,oracle = Path(tmp)/"candidate",Path(tmp)/"oracle"
    index = repo/".git/index"
    for root in (repo,oracle):
        root.mkdir()
        git(root,"init","-q","--object-format=sha1")
        a,b = [git(root,"hash-object","-w","--stdin",data=x).strip() for x in (b"a",bytes(range(256)))]
    empty = compare("empty",[])
    compare("one",[(b"file",a)])
    compare("changed",[(b"file",b)])
    compare("raw",[(n,a) for n in [b"\xff",b"a.c",b"a",b"\t\n",b"\x80"]])
    compare("capacity",[(str(i).encode(),a) for i in range(128)])
    long = [(b"a%02d"%i+b"x"*252,b) for i in range(35)]
    compare("limit",long+[(b"z"*66,b)])
    print("PASS 6 Git tree IDs, raw bodies and repeat writes")
    for entries in ([(b"a/b",a)],long+[(b"z"*67,b)],[(b"missing",b"1"*40)],[(b"wrong",empty)]):
        stage(entries)
        invoke(2)
    index.write_bytes(index.read_bytes()[:-1]+b"extra")
    invoke(2)
    print("PASS nested, oversized, missing, wrong type and bad checksum refused")
    def row(name):
        return bytes(20)+len(name).to_bytes(2,"big")+name
    for packet in (row(b""),row(b"x/x"),row(b"x\0"),row(b"x")*2,row(b"z")+row(b"a"),
                   row(b"a")[:-1],row(b"a"*256),b"".join(row(b"%03d"%i) for i in range(129))):
        call(repo,binary,data=packet,status=2)
    print("PASS 8 malformed or unsupported packets refused")
