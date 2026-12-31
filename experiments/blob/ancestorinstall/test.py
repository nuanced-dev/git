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


for role in ("AUTHOR","COMMITTER"):
    for key,value in (("NAME","Test"),("EMAIL","test@example.org"),("DATE","1117148400 +0000")):
        os.environ[f"GIT_{role}_{key}"] = value


def commit(tree,*parents):
    args = [x for p in parents for x in ("-p",p)]
    return git("commit-tree",tree,*args,data=b"snapshot\n").strip()


def report(tree, status=0):
    return install(commit(tree),status)


def install(tree,status=0):
    return run("python3",here/"files.py",".git",tree,"0",status=status)


def witness(files):
    return b"".join(host.fields(*row) for row in host.read(".git/objects",files))


def make(rows):
    listing = b"".join((b"040000 tree " if d else b"100644 blob ")+oid+b"\t"+p+b"\0"
                       for d,p,oid in rows)
    tree = git("mktree","-z",data=listing).strip()
    return tree


def compare(rows,*parents):
    tree = make(rows)
    oid = commit(tree,*parents)
    with tempfile.TemporaryDirectory() as d:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(d)/"index"))
        subprocess.run(["/git/git","read-tree",oid],env=env,check=True)
        expected = subprocess.check_output(["/git/git","ls-files","--stage","-z"],env=env)
        assert not install(oid)
        actual = index.read_bytes()
        inode = index.stat().st_ino
        assert not install(oid,2)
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
    compare(rows,commit(x))
    compare(rows,commit(x),commit(y))
    print("PASS same tree in root, child and merge matches git read-tree")
    start, files, frame = prepare(".git/objects",root)
    packet = start+pairs(files)+staged(files)+frame
    assert not run(here.parent/"treeindex/candidate",data=packet)
    draft = run(here.parent/"treeindexwrite/candidate",data=bytes(20)+packet)
    digest = hashlib.sha1(draft[:-20]).digest()
    prefix = bytes(5)+digest*2
    checked = start+pairs(files)+staged(files)+witness(files)+frame
    expected = draft[:-20]+digest
    assert run(here.parent/"sourceinstall/candidate",data=prefix+checked)==expected
    chain,_ = host.history(".git/objects",commit(root),0)
    prefix += chain
    header,_ = host.source(".git/objects",commit(root))
    assert run(checker,data=prefix+header+checked[40:])==expected
    other,_ = host.source(".git/objects",commit(x))
    assert not run(checker,data=prefix+other+checked[40:],status=2)
    for i in (2,42,83,123):
        bad = bytearray(header)
        bad[i] ^= 1
        assert not run(checker,data=prefix+bad+checked[40:],status=2)
    with patch.object(host,"source",return_value=(other,root)):
        try:
            host.install(".git",commit(x))
        except subprocess.CalledProcessError:
            pass
        else:
            raise AssertionError("wrong tree installed")
    assert not index.exists() and not lock.exists()
    print("PASS valid substitute tree with correct checksum and 4 altered commit fields refused")
    for bad in (a,root,b"0"*40,b"short"):
        assert not install(bad,2) and not index.exists() and not lock.exists()
    print("PASS blob, tree, missing and short commit IDs refused")
    base = commit(root)
    middle = commit(y,base)
    merge = commit(x,middle,base)
    git("update-ref","HEAD",merge)
    for depth,target in enumerate((merge,middle,base)):
        selector = f"HEAD~{depth}"
        assert git("rev-parse",selector).strip() == target
        git("read-tree",selector)
        listing = git("ls-files","--stage","-z")
        index.unlink()
        assert not run("python3",here/"files.py",".git",merge,str(depth))
        assert git("ls-files","--stage","-z") == listing
        assert git("write-tree").strip() == git("rev-parse",selector+"^{tree}").strip()
        index.unlink()
    print("PASS HEAD~0, HEAD~1 and HEAD~2 staged listings and tree IDs match Git")
    pre = bytes(5)+digest*2
    def attempt(history,status=2):
        return run(checker,data=pre+history+header+checked[40:],status=status)
    one,_ = host.history(".git/objects",merge,1)
    two,_ = host.history(".git/objects",merge,2)
    assert attempt(two,0) == expected
    assert not attempt(one)
    # Keep the intermediate frame intact and change just its claimed body.
    pos = two.index(b"tree "+y+b"\nparent ")+5
    assert not attempt(two[:pos]+x+two[pos+40:])
    assert not attempt(two[:-1])
    assert not attempt(bytes([1])+two[1:])
    for depth in ("3","32","-1","01"):
        assert not run("python3",here/"files.py",".git",merge,depth,status=2)
        assert not index.exists() and not lock.exists()
    print("PASS second parent, altered intermediate body, truncation and depth mismatch refused")
    print("PASS missing ancestor, depth 32 and two malformed selectors refused")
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
    root_commit = commit(root)
    for method, effect in (("write",OSError("interrupted")),("link",compete)):
        with patch.object(host.os,method,side_effect=effect):
            try:
                host.install(".git",root_commit)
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
    print("PASS busy lock, symlinks, interrupted write and late competing index")
    late = git("hash-object","-w","--stdin",data=b"last blob").strip()
    tree = make([(0,b"a",a),(0,b"z",late)])
    def obj(oid):
        return Path(".git/objects")/oid[:2].decode()/oid[2:].decode()
    original = obj(late).read_bytes()
    for replacement in (None,b"corrupt",obj(a).read_bytes(),obj(y).read_bytes()):
        obj(late).unlink()
        if replacement is not None:
            obj(late).write_bytes(replacement)
        assert not report(tree,2)
        assert not index.exists() and not lock.exists()
        obj(late).write_bytes(original)
    print("PASS M123 refused missing, corrupt, swapped and tree targets")
    last = Path(".git/objects")/y[:2].decode()/y[2:].decode()
    last.write_bytes(b"broken")
    assert not report(root,2)
    assert not index.exists() and not lock.exists()
    print("PASS corrupt final subtree leaves no index or lock")
