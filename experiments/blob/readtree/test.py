"""Compare independent indexes sharing a disposable object store."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
from import_tree import listing_packet, index_packet

for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]
os.environ.update(GIT_EXEC_PATH="/git",GIT_CONFIG_NOSYSTEM="1",
                  GIT_CONFIG_GLOBAL="/dev/null",GIT_INDEX_VERSION="2")
driver = Path("import_tree.py").resolve()
binary = driver.with_name("candidate")


def run(*args,data=b"",status=0,idx=None):
    env = os.environ.copy()
    if idx:
        env["GIT_INDEX_FILE"] = str(idx)
    p = subprocess.run(args,input=data,env=env,capture_output=True,timeout=60)
    assert p.returncode == status, (args,p.returncode,p.stderr[:150])
    if status:
        assert not p.stdout
    return p.stdout


def git(*args,**kw):
    return run("/git/git",*args,**kw)


def make(files):
    if not files:
        return git("hash-object","-w","-t","tree","--stdin").strip()
    scratch = root/"scratch"
    scratch.unlink(missing_ok=True)
    data = b"".join(b"100644 "+oid+b"\t"+path+b"\0" for oid,path in files)
    git("update-index","-z","--index-info",idx=scratch,data=data)
    return git("write-tree",idx=scratch).strip()


def invoke(tree,status=0):
    result = run(sys.executable,driver,"read-tree",tree,status=status)
    assert Path("a").read_bytes() == b"later" and not Path("dir").exists()
    return result


def check(tree):
    oracle = root/"oracle"
    oracle.unlink(missing_ok=True)
    assert invoke(tree) == git("read-tree",tree,idx=oracle) == b""
    assert git("ls-files","--stage","-z") == git("ls-files","--stage","-z",idx=oracle)
    old = index.read_bytes()
    invoke(empty,128)
    assert index.read_bytes() == old
    assert git("write-tree").strip() == git("write-tree",idx=oracle).strip() == tree
    index.unlink()


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    os.chdir(root)
    git("init","-q","--template=","--object-format=sha1","repo")
    os.chdir(root/"repo")
    index,lock = Path(".git/index"),Path(".git/index.lock")
    Path("a").write_bytes(b"later")
    a,b = [git("hash-object","-w","--stdin",data=x).strip() for x in (b"first",b"\0last")]
    empty = make([])
    rows = [(a,b"a.c"),(b,b"a/f"),(a,b"dir/:\xff\t\n"),(b,b"dir/child/f"),(b,b"z")]
    mixed = make(rows)
    for tree in [empty,make([(a,b"a")]),mixed,make([(b,b"a")])]:
        check(tree)
    print("PASS 4 Git stage listings and reconstructed IDs, including empty and nested trees")
    lock.write_bytes(b"held")
    invoke(empty,128)
    assert lock.read_bytes() == b"held" and not index.exists()
    lock.unlink()
    index.symlink_to(Path("../a"))
    invoke(empty,128)
    assert index.is_symlink() and not lock.exists()
    index.unlink()
    print("PASS existing indexes, foreign lock, symlink and worktree edits preserved")
    nested = git("mktree",data=b"040000 tree "+empty+b"\tempty\n").strip()
    for oid in (a,nested,b"f"*40,b"HEAD"):
        invoke(oid,128)
        assert not index.exists()
    late = make([(a,b"a"),(b,b"z")])
    obj = Path(".git/objects")/b[:2].decode()/b[2:].decode()
    obj.unlink()
    invoke(late,128)
    obj.write_bytes(b"corrupt")
    invoke(late,128)
    assert not index.exists() and not lock.exists()
    print("PASS late blob failure leaves no index, empty subtree and wrong roots refused")
    packet = index_packet(rows)
    run(binary,data=listing_packet(rows)+packet)
    for bad in [rows[:-1],rows[::-1],rows+rows[:1],[(b,b"a.c")]+rows[1:],
                [(a,b"a.b")]+rows[1:],[(a.upper(),b"a.c")]+rows[1:]]:
        run(binary,data=listing_packet(bad)+packet,status=2)
    for bad in [rows[::-1],rows+rows[-1:],[(a,b"a"),(b,b"a.c"),(b,b"a/f")]]:
        run(binary,data=listing_packet(bad)+index_packet(bad),status=2)
    run(binary,data=listing_packet(rows)+packet[:-1],status=2)
    print("PASS 10 mismatched, truncated or invalid projections rejected")
