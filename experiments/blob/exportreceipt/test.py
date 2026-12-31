"""Check snapshots against Git's raw tree bodies in a disposable repository."""
from branchinstall.files import install
import files as host
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import shutil
from checkoutall.export import export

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


def attach(oid):
    git("update-ref","refs/heads/main",oid)
    git("symbolic-ref","HEAD","refs/heads/main")
    assert git("rev-parse","HEAD").strip()==oid


def state():
    if not index.is_symlink() and not index.exists():
        return None
    info = index.lstat()
    # Reads can update atime. Compare content, identity and write metadata.
    data = os.readlink(index) if index.is_symlink() else index.read_bytes()
    return info.st_dev,info.st_ino,info.st_mode,info.st_mtime_ns,info.st_ctime_ns,data


def check(oid,status=0):
    before = state()
    assert not run("python3",here/"files.py",".git","main",oid,status=status)
    assert state()==before and not lock.exists()


def make(rows):
    listing = b"".join((b"040000 tree " if d else b"100644 blob ")+oid+b"\t"+p+b"\0"
                       for d,p,oid in rows)
    tree = git("mktree","-z",data=listing).strip()
    return tree


def compare(rows,*parents):
    tree = make(rows)
    oid = commit(tree,*parents)
    attach(oid)
    with tempfile.TemporaryDirectory() as d:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(d)/"index"))
        subprocess.run(["/git/git","read-tree","HEAD"],env=env,check=True)
        expected = subprocess.check_output(["/git/git","ls-files","--stage","-z"],env=env)
        install(".git",b"main",oid)
        export()
        oracle = Path(d)/"oracle"
        subprocess.run(["/git/git","checkout-index","--prefix="+str(oracle)+"/","--all"],env=env,check=True)
        reference = sorted((b"out/"+os.fsencode(p.relative_to(oracle)),p.read_bytes())
                           for p in oracle.rglob("*") if p.is_file())
        assert host.manifest("out")==reference
        assert len(reference)==expected.count(b"\0")
        actual = index.read_bytes()
        inode = index.stat().st_ino
        check(oid)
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
        if Path("out").exists():
            shutil.rmtree("out")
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
    print("PASS 6 fresh indexes and exports match Git including empty and raw paths")
    compare(rows,commit(x))
    compare(rows,commit(x),commit(y))
    print("PASS same tree in root, child and merge matches git read-tree HEAD")
    compare([(1,b"%03d"%i,x) for i in range(128)])
    print("PASS 9 independent Git exports match through 128 files")
    tip = commit(root)
    attach(tip)
    install(".git",b"main",tip)
    export()
    check(tip)
    original = index.read_bytes()
    data,_,_ = host.collect(".git",b"main",tip)
    items = host.manifest("out")
    assert not run(checker,data=host.packet(items)+data)
    path,body = items[-1]
    for bad in ([],items[::-1],items[:-1],items+items[:1],
                items[:-1]+[(b"bad/"+path[4:],body)],items[:-1]+[(path,body+b"!")]):
        assert not run(checker,data=host.packet(bad)+data,status=2)
    print("PASS 6 bad manifests refused including a wrong prefix and reversed order")
    target = Path(os.fsdecode(path))
    target.unlink()
    check(tip,2)
    target.symlink_to("../a.c")
    check(tip,2)
    target.unlink()
    target.write_bytes(body+b"!")
    check(tip,2)
    target.write_bytes(body)
    extra = Path("out/extra")
    extra.write_bytes(b"unexpected")
    check(tip,2)
    extra.unlink()
    check(tip)
    assert index.read_bytes()==original
    print("PASS missing, symlinked, edited and extra files refused with the original index")
    git("update-index","--cacheinfo",b"100644,"+b+b",a.c")
    swapped = index.read_bytes()
    assert original!=swapped and hashlib.sha1(swapped[:-20]).digest()==swapped[-20:]
    check(tip,2)
    assert host.manifest("out")==items
    Path("out/a.c").write_bytes(bytes(range(256)))
    check(tip,2)
    print("PASS a different valid index refused even when the export follows its edit")
    index.write_bytes(original)
    Path("out/a.c").write_bytes(b"abc")
    check(tip)
    attach(commit(root,tip))
    check(tip,2)
    print("PASS stale branch tip refused with identical tree, index and export")
