"""Check snapshots against Git's raw tree bodies in a disposable repository."""
from files import packet, prepare, read
import os
from pathlib import Path
import subprocess
import tempfile

here = Path.cwd()
checker = here/"candidate"
for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]
os.environ.update(GIT_EXEC_PATH="/git",GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL="/dev/null")


def run(*args,data=b"",status=0):
    p = subprocess.run(args,input=data,capture_output=True,timeout=30)
    assert p.returncode == status, (args,p.returncode,p.stderr[:160])
    return p.stdout


def git(*args,**kw):
    return run("/git/git",*args,**kw)


def report(tree, status=0):
    return run("python3",here/"files.py",".git/objects",tree,status=status)


def make(rows):
    listing = b"".join((b"040000 tree " if d else b"100644 blob ")+oid+b"\t"+p+b"\0"
                       for d,p,oid in rows)
    tree = git("mktree","-z",data=listing).strip()
    return tree


def compare(rows):
    tree = make(rows)
    expected = bytearray()
    for row in git("ls-tree","-rz",tree)[:-1].split(b"\0"):
        meta, name = row.split(b"\t",1)
        body = git("cat-file","blob",meta.split()[2])
        for value in (name,body):
            expected.extend(len(value).to_bytes(2,"big")+value)
    assert report(tree) == expected
    return tree


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    git("init","-q","--template=","--object-format=sha1")
    a,b = [git("hash-object","-w","--stdin",data=data).strip() for data in (b"abc",bytes(range(256)))]
    empty = make([])
    assert not report(empty,2)
    x = compare([(0,b"leaf",a)])
    y = compare([(0,b"leaf",b)])
    mixed = compare([(0,b"raw\t\n",a),(0,b"\xff",b)])
    rows = [(0,b"a.c",a),(1,b"a",mixed),(0,b"a0",b),(1,b"empty",empty),
            (1,b"same",mixed),(1,b"\xff",y)]
    root = compare(rows)
    long = make([(0,b"n"*255,b)])
    compare([(1,b"p"*255,long)])
    print("PASS 5 Git source sets including shared trees and a 511-byte path")
    start, files, frame = prepare(".git/objects",root)
    assert files[1]==(b"a/raw\t\n",a)
    sources = list(read(".git/objects", files))

    def refuse(ids, rows):
        assert not run(checker,data=packet(start,ids,rows,frame),status=2)

    replacement = files[:1]+[(files[1][0],b)]+files[2:]
    other = list(read(".git/objects", replacement))
    refuse(replacement, other)
    refuse(files, other)
    refuse(replacement, sources)
    print("PASS replacement blob refused even with matching ID and body")
    for ids in (files[1:],files[:-1],files[::-1],files+files[:1]):
        refuse(ids,list(read(".git/objects",ids)))
    for pos in (0,1,-1):
        p, body, name, digest, raw = sources[pos]
        for row in ((p+b"!",body,name,digest,raw),(p,body+b"!",name,digest,raw),
                    (p,body,name,digest,raw[:-1]),(p,body,name,b"0"*40,raw)):
            altered = sources.copy()
            altered[pos] = row
            refuse(files,altered)
    print("PASS 4 list changes and 12 path, body, frame or digest faults refused")
    for tree in (root, make(rows[:-1])):
        prefix, ids, raw = prepare(".git/objects",tree)
        values = list(read(".git/objects", ids))
        path, body, *rest = values[0]
        values[0] = (path,body+b"!",*rest)
        assert not run(checker,data=packet(prefix,ids,values,raw),status=2)
    print("PASS same hidden edit refused in two different trees")
    cap = [(1,b"%03d"%i,x) for i in range(128)]
    compare(cap)
    extra = make(cap[:-1]+[(1,b"127",mixed)])
    assert len(git("ls-tree","-rz",extra).split(b"\0"))==130
    assert not report(extra,2)
    deep = make([(1,b"outer",root)])
    assert git("ls-tree","-rz",deep)
    assert not report(deep,2)
    print("PASS 128 paths match Git, 129 paths and a third level refused")
    last = Path(".git/objects")/y[:2].decode()/y[2:].decode()
    last.write_bytes(b"broken")
    assert not report(root,2)
    print("PASS corrupt final subtree leaves stdout empty")
    big = git("hash-object","-w","--stdin",data=b"z"*9999).strip()
    blank = git("hash-object","-w","--stdin",data=b"").strip()
    leaf = compare([(0,b"blank",blank),(0,b"last",big)])
    last = Path(".git/objects")/big[:2].decode()/big[2:].decode()
    last.unlink()
    assert not report(leaf,2)
    print("PASS empty and 9999-byte blobs match Git, missing last blob emits nothing")
