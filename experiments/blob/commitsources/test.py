"""Check snapshots against Git's raw tree bodies in a disposable repository."""
from files import source, snapshot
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



def make(rows):
    listing = b"".join((b"040000 tree " if d else b"100644 blob ")+oid+b"\t"+p+b"\0"
                       for d,p,oid in rows)
    tree = git("mktree","-z",data=listing).strip()
    return tree


objects = ".git/objects"


def report(x,status=0):
    return run("python3",here/"files.py",objects,x,status=status)


for role in ("AUTHOR","COMMITTER"):
    for key,value in (("NAME","Test"),("EMAIL","test@example.org"),("DATE","1117148400 +0000")):
        os.environ[f"GIT_{role}_{key}"] = value


def commit(tree,*parents):
    args = [arg for p in parents for arg in ("-p",p)]
    return git("commit-tree",tree,*args,"-m","fixture").strip()


def compare(oid):
    expected = bytearray()
    for row in git("ls-tree","-rz",oid)[:-1].split(b"\0"):
        meta, name = row.split(b"\t",1)
        body = git("cat-file","blob",meta.split()[2])
        for value in (name,body):
            expected.extend(len(value).to_bytes(2,"big")+value)
    assert report(oid) == expected


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    git("init","-q","--template=","--object-format=sha1")
    a,b,c = [git("hash-object","-w","--stdin",data=data).strip()
             for data in (b"",bytes(range(256)),b"x"*9999)]
    x,y = [make([(0,b"raw\t\xff",v)]) for v in (a,b)]
    trees = [make([(0,b"a.c",a),(1,b"a",t),(0,b"a0",c),(1,b"same",t)])
             for t in (x,y)]
    root = commit(trees[0])
    left = commit(trees[1],root)
    side = commit(x,root)
    merge = commit(trees[0],left,side)
    same = commit(trees[0],merge)
    for oid in (root,left,side,merge,same):
        compare(oid)
    print("PASS 5 Git snapshots including a merge and repeated tree")
    print("PASS shared subtrees, raw names, empty and 9999-byte blobs")
    first, second = [source(objects,v)[0] for v in (root,left)]
    old, new = [snapshot(objects,v)[0] for v in trees]
    for data in (first+new,second+old):
        assert not run(checker,data=data,status=2)
    print("PASS both whole-tree swaps refused with matching source bytes")
    for data in (first[:2]+left+first[42:]+old,first+old[:-1],first+old+b"!",
                 first[:43]+b"!"+first[44:]+old,first[:83]+b"0"*40+first[123:]+old,
                 first[:5],first+old[:81]):
        assert not run(checker,data=data,status=2)
    print("PASS 7 ID, path, digest and framing faults refused")
    forged = git("hash-object","-w","--literally","-t","commit","--stdin",
                 data=b"tree "+trees[0]+b"\n").strip()
    blob = git("hash-object","-w","--stdin",data=git("cat-file","commit",root)).strip()
    for bad in (forged,blob):
        assert not run(checker,data=source(objects,bad)[0]+old,status=2)
    for bad in (commit(make([])),commit(make([(1,b"outer",trees[0])])),b"HEAD",b"0"*40):
        assert not report(bad,2)
    print("PASS malformed commit, blob, empty tree, deep tree and bad requests refused")
    def loose(oid):
        return Path(objects)/oid[:2].decode()/oid[2:].decode()
    loose(left).write_bytes(loose(root).read_bytes())
    assert not report(left,2)
    loose(c).unlink()
    assert not report(root,2)
    print("PASS replaced commit and missing blob emit no partial source bytes")
