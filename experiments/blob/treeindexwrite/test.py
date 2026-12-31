"""Check snapshots against Git's raw tree bodies in a disposable repository."""
from files import pairs, prepare, staged
import hashlib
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
    with tempfile.TemporaryDirectory() as d:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(d)/"index"))
        subprocess.run(["/git/git","read-tree",tree],env=env,check=True)
        expected = subprocess.check_output(["/git/git","ls-files","--stage","-z"],env=env)
        actual = report(tree)
        assert actual[:8] == b"DIRC"+(2).to_bytes(4,"big")
        assert hashlib.sha1(actual[:-20]).digest() == actual[-20:]
        ref = Path(d)/"reference"
        env["GIT_INDEX_FILE"] = str(ref)
        subprocess.run(["/git/git","update-index","-z","--index-info"],
                       input=git("ls-tree","-rz",tree),env=env,check=True)
        if not expected:
            # Empty input alone leaves the reference index absent.
            seed = git("hash-object","-w","--stdin").strip()
            subprocess.run(["/git/git","update-index","--add","--cacheinfo",
                            b"100644,"+seed+b",seed"],env=env,check=True)
            subprocess.run(["/git/git","update-index","--force-remove","seed"],env=env,check=True)
        assert ref.read_bytes() == actual
        dst = Path(d)/"candidate"
        dst.write_bytes(actual)
        env["GIT_INDEX_FILE"] = str(dst)
        assert subprocess.check_output(["/git/git","ls-files","--stage","-z"],env=env)==expected
        assert subprocess.check_output(["/git/git","write-tree"],env=env).strip()==tree
    assert rebuild(tree) == tree
    return tree


def rebuild(tree):
    # The index starts empty and never sees the original tree's cache entries.
    with tempfile.TemporaryDirectory() as d:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(d)/"index"))
        listing = git("ls-tree","-rz",tree)
        subprocess.run(["/git/git","update-index","-z","--index-info"],
                       input=listing,env=env,check=True)
        return subprocess.check_output(["/git/git","write-tree"],env=env).strip()


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    git("init","-q","--template=","--object-format=sha1")
    a,b = [git("hash-object","-w","--stdin",data=data).strip() for data in (b"abc",bytes(range(256)))]
    empty = compare([])
    x = compare([(0,b"leaf",a)])
    y = compare([(0,b"leaf",b)])
    mixed = compare([(0,b"raw\t\n",a),(0,b"\xff",b)])
    rows = [(0,b"a.c",a),(1,b"a",mixed),(0,b"a0",b),
            (1,b"same",mixed),(1,b"\xff",y)]
    root = compare(rows)
    long = make([(0,b"n"*255,b)])
    compare([(1,b"p"*255,long)])
    print("PASS 6 byte-identical Git indexes including empty root and shared subtrees")
    variants = [(rows+[(1,n,empty)],root) for n in (b"0",b"middle",b"\xffz")]
    variants += [([(1,b"only",empty)],empty),
                 (rows+[(1,b"one",empty),(1,b"two",empty)],root)]
    for changed,base in variants:
        altered = make(changed)
        assert altered != base
        assert git("ls-tree","-rz",altered) == git("ls-tree","-rz",base)
        assert git("ls-tree","-dz",altered) != git("ls-tree","-dz",base)
        assert rebuild(altered) == base
        start, files, frame = prepare(".git/objects",altered)
        data = start+pairs(files)+staged(files)+frame
        assert not run(checker,data=bytes(20)+data,status=2)
        assert not report(altered,2)
    print("PASS 5 trees lose empty directories in fresh Git indexes")
    print("PASS M115 refuses all 5")
    start, files, frame = prepare(".git/objects",root)
    assert files[1]==(b"a/raw\t\n",a)
    packet = start+pairs(files)+staged(files)+frame
    assert not run(here.parent/"treeindex/candidate",data=packet)
    marker = bytes(range(20))
    assert run(checker,data=marker+packet) == report(root)[:-20]+marker
    for bad in ([(files[0][0],b),files[1],(files[2][0],a)]+files[3:],[],files[::-1],files[1:],files[:-1],files+files[:1],files[:1]+files[2:],
                files[:1]+[(b"a.raw\t\n",a)]+files[2:],
                files[:1]+[(files[1][0],b)]+files[2:],
                files[:1]+[(b"same/raw\t\n",a)]+files[2:]):
        assert not run(checker,data=bytes(20)+start+pairs(files)+staged(bad)+frame,status=2)
        assert not run(checker,data=bytes(20)+start+pairs(bad)+staged(bad)+frame,status=2)
    print("PASS 10 bad staged lists and 10 matching snapshot changes refused including ID swaps and omissions")
    cap = [(1,b"%03d"%i,x) for i in range(128)]
    compare(cap)
    extra = make(cap[:-1]+[(1,b"127",mixed)])
    assert len(git("ls-tree","-rz",extra).split(b"\0"))==130
    assert not report(extra,2)
    deep = make([(1,b"outer",root)])
    assert git("ls-tree","-rz",deep)
    assert not report(deep,2)
    print("PASS 128-path index matches Git byte for byte, 129 paths and a third level refused")
    last = Path(".git/objects")/y[:2].decode()/y[2:].decode()
    last.write_bytes(b"broken")
    assert not report(root,2)
    print("PASS corrupt final subtree leaves stdout empty")
