"""Check snapshots against Git's raw tree bodies in a disposable repository."""
from files import pairs, prepare, staged
import files as host
from unittest.mock import patch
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
    return run("python3",here/"files.py",".git",tree,status=status)


def witness(files):
    return b"".join(host.fields(*row) for row in host.read(".git/objects",files))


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
        assert not report(tree)
        actual = index.read_bytes()
        inode = index.stat().st_ino
        assert not report(tree,2)
        assert index.stat().st_ino == inode and index.read_bytes() == actual and not lock.exists()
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
        assert git("ls-files","--stage","-z")==expected
        assert git("write-tree").strip()==tree
        index.unlink()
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
    index,lock = Path(".git/index"),Path(".git/index.lock")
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
    print("PASS 6 exact Git indexes installed and identical retries refused")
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
        data = start+pairs(files)+staged(files)+witness(files)+frame
        assert not run(checker,data=bytes(45)+data,status=2)
        assert not report(altered,2)
    print("PASS 5 trees lose empty directories in fresh Git indexes")
    print("PASS M117 refuses all 5")
    start, files, frame = prepare(".git/objects",root)
    assert files[1]==(b"a/raw\t\n",a)
    packet = start+pairs(files)+staged(files)+frame
    assert not run(here.parent/"treeindex/candidate",data=packet)
    draft = run(here.parent/"treeindexwrite/candidate",data=bytes(20)+packet)
    digest = hashlib.sha1(draft[:-20]).digest()
    prefix = bytes(5)+digest*2+start+pairs(files)+staged(files)
    sources = list(host.read(".git/objects",files))
    for i in range(5):
        last = list(sources[-1])
        last[i] += b"!"
        changed = b"".join(host.fields(*row) for row in sources[:-1]+[last])
        assert not run(checker,data=prefix+changed+frame,status=2)
    packet = start+pairs(files)+staged(files)+witness(files)+frame
    assert run(checker,data=bytes(5)+digest*2+packet)==draft[:-20]+digest
    for prefix in (bytes(5)+bytes(20)+digest,bytes(5)+digest+bytes(20),
                   bytes([1])+bytes(4)+digest*2,bytes(4)+bytes([1])+digest*2+b"x"):
        assert not run(checker,data=prefix+packet,status=2)
    for bad in ([(files[0][0],b),files[1],(files[2][0],a)]+files[3:],[],files[::-1],files[1:],files[:-1],files+files[:1],files[:1]+files[2:],
                files[:1]+[(b"a.raw\t\n",a)]+files[2:],
                files[:1]+[(files[1][0],b)]+files[2:],
                files[:1]+[(b"same/raw\t\n",a)]+files[2:]):
        assert not run(checker,data=bytes(5)+digest*2+start+pairs(files)+staged(bad)+witness(files)+frame,status=2)
        assert not run(checker,data=bytes(5)+digest*2+start+pairs(bad)+staged(bad)+witness(bad)+frame,status=2)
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
    for target in (index,lock):
        target.write_bytes(b"occupied")
        assert not report(root,2) and target.read_bytes()==b"occupied"
        target.unlink()
        target.symlink_to("HEAD")
        before = Path(".git/HEAD").read_bytes()
        assert not report(root,2) and target.is_symlink() and Path(".git/HEAD").read_bytes()==before
        target.unlink()
    real_link = os.link
    def compete(*args,**kwargs):
        index.write_bytes(b"winner")
        real_link(*args,**kwargs)
    for method, effect in (("write",OSError("interrupted")),("link",compete)):
        with patch.object(host.os,method,side_effect=effect):
            try:
                host.install(".git",root)
            except OSError:
                pass
            else:
                raise AssertionError(method)
        assert not lock.exists()
        if method=="link":
            assert index.read_bytes()==b"winner"
            index.unlink()
        else:
            assert not index.exists()
    print("PASS digest and presence mismatches, busy lock, symlinks, interrupted write and late competing index")
    late = git("hash-object","-w","--stdin",data=b"last blob").strip()
    tree = make([(0,b"a",a),(0,b"z",late)])
    def obj(oid):
        return Path(".git/objects")/oid[:2].decode()/oid[2:].decode()
    original = obj(late).read_bytes()
    for replacement in (None,b"corrupt",obj(a).read_bytes(),obj(y).read_bytes()):
        obj(late).unlink()
        if replacement is not None:
            obj(late).write_bytes(replacement)
        assert not run("python3",here.parent/"treeinstall/files.py",".git",tree)
        assert index.exists()
        index.unlink()
        assert not report(tree,2)
        assert not index.exists() and not lock.exists()
        obj(late).write_bytes(original)
    print("PASS M116 installed all 4 damaged cases, M117 refused missing, corrupt, swapped and tree targets")
    print("PASS 5 altered final witness fields refused with the correct index checksum")
    last = Path(".git/objects")/y[:2].decode()/y[2:].decode()
    last.write_bytes(b"broken")
    assert not report(root,2)
    assert not index.exists() and not lock.exists()
    print("PASS corrupt final subtree leaves no index or lock")
