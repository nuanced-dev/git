"""Read an unmodified experiments subtree from a Git pack on stdin."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

here = Path.cwd()
root = b"411c67b884274da4d2c5e27aa34fe3b852918eab"
for k in list(os.environ):
    if k.startswith("GIT_"):
        del os.environ[k]
os.environ.update(GIT_EXEC_PATH="/git",GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL="/dev/null")
isolated = {**os.environ,"PATH":"/nonexistent"}
isolated.pop("GIT_EXEC_PATH")


def git(*args,data=b""):
    return subprocess.run(["/git/git",*args],input=data,capture_output=True,check=True).stdout


def command(args):
    return subprocess.run([sys.executable,"-B",here/"cli.py","--git-dir",".git",*args],
                          env=isolated,capture_output=True,timeout=30)


def compare(tree,path,blob=False,status=0):
    args = ["cat-file","blob"] if blob else ["rev-parse","--verify"]
    args.append(tree+b":"+path)
    expected = subprocess.run(["/git/git",*args],capture_output=True)
    actual = command(args)
    assert actual.returncode==expected.returncode==status,(path,actual.returncode,expected.stderr[:120])
    assert actual.stdout==expected.stdout and (not status or not actual.stdout),path
    return actual.stdout


def lookup(body,key,expected=None):
    proc = subprocess.run([here/"candidate"],input=bytes([len(key)])+key+body,capture_output=True)
    assert (proc.returncode,proc.stdout)==((2,b"") if expected is None else (0,expected))


with tempfile.TemporaryDirectory() as temp:
    os.chdir(temp)
    git("init","-q","--template=","--object-format=sha1")
    subprocess.run(["/git/git","unpack-objects","-q"],stdin=sys.stdin.buffer,check=True)
    git("fsck","--strict","--no-dangling",root)
    print("PASS pinned experiments tree",root.decode(),"strict fsck")
    for path,count in [(b"blob",154),(b"blob/evidence",169)]:
        tree = compare(root,path).strip()
        rows = git("ls-tree","-z",tree).split(b"\0")[:-1]
        assert len(rows)==count
        for row in (rows[0],rows[count//2],rows[-1]):
            info,name = row.split(b"\t",1)
            assert compare(root,path+b"/"+name).strip()==info.split()[-1]
        print("PASS",path.decode(),count,"entries, first, middle and last IDs match Git")
    files = git("ls-tree","-rz","--name-only",root,"blob/checkoutall").split(b"\0")[:-1]
    assert len(files)==9
    for path in files:
        compare(root,path)
        compare(root,path,True)
    print("PASS checkoutall recovered all 9 files and IDs from the actual source tree")
    for path in (b"site/assets/mark.svg",b"blob/trees/specs/Lib.antt",b"blob/fixedroles/src/lib.rt",b"blob/evidence/fixedroles/README.md"):
        compare(root,path,True)
        print("PASS cat-file blob",path.decode())
    large = b"blob/trees/src/lib.rt"
    oid = compare(root,large).strip()
    assert len(git("cat-file","blob",oid))==11268
    refused = command(["cat-file","blob",root+b":"+large])
    assert refused.returncode==128 and not refused.stdout
    print("LIMIT trees/src/lib.rt ID matched, 11268-byte body refused")
    for path in (b"blob/no-such-tool",b"blob/trees/src/lib",b"blob/trees/main.rs/x"):
        compare(root,path,status=128)
    data = bytes(range(256))
    blob = git("hash-object","-w","--stdin",data=data).strip()
    ident = bytes.fromhex(blob.decode())
    raw = b"\xff\t\n"
    tree = git("mktree","-z",data=b"100644 blob "+blob+b"\t"+raw+b"\0").strip()
    assert compare(tree,raw,True)==data
    print("PASS missing, prefix and non-directory lookups, binary name and body")
    first = b"100644 a\0"+ident
    late = b"100644 z\0"+ident
    lookup(first+late,b"a",b"\0"+blob)
    for body in (first+late[:-1],first+first,late+first,first+b"100755 z\0"+ident,
                 first+b"40000 a\0"+ident,first+b"x"*10000):
        lookup(body,b"a")
    print("PASS six malformed or unsupported trees refused despite a matching name")
    # A correct entry must not hide a missing or substituted loose object.
    leaf = Path(".git/objects")/blob[:2].decode()/blob[2:].decode()
    leaf.unlink()
    for _ in range(2):
        result = command(["cat-file","blob",tree+b":"+raw])
        assert result.returncode==128 and not result.stdout
        if not leaf.exists():
            import zlib
            leaf.write_bytes(zlib.compress(b"blob 1\0x"))
    print("PASS missing and substituted blobs refused without output")
