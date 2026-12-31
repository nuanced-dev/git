"""Check group boundaries against Git in a disposable SHA-1 repository."""
import os
from pathlib import Path
import subprocess
import tempfile

for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]
os.environ.update(GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL="/dev/null",GIT_INDEX_VERSION="2")
binary = Path("candidate").resolve()


def run(*args,data=b"",status=0):
    p = subprocess.run(args,input=data,capture_output=True,timeout=30)
    assert p.returncode == status, (args,p.returncode,p.stderr[:150])
    if status:
        assert not p.stdout
    return p.stdout


def git(*args,data=b""):
    return run("/git/git",*args,data=data)


def packet(paths):
    return b"".join(bytes.fromhex(oid.decode())+len(p).to_bytes(2,"big")+p for p in paths)


def compare(label,paths):
    Path(".git/index").unlink(missing_ok=True)
    if paths:
        git("update-index","-z","--index-info",
            data=b"".join(b"100644 "+oid+b"\t"+p+b"\0" for p in paths))
    else:
        git("read-tree","--empty")
    names = git("ls-files","-z").split(b"\0")[:-1]
    assert sorted(paths) == names
    data = run(binary,data=packet(names))
    tree = git("write-tree").strip()
    roots = git("ls-tree","-z",tree).split(b"\0")[:-1]
    dirs = 0
    for row in roots:
        meta,_,name = row.partition(b"\t")
        mode,kind,target = meta.split()
        directory = kind == b"tree"
        flag,k,n = data[:3]
        assert k and flag == directory and data[3:3+n] == name
        data = data[3+n:]
        if directory:
            dirs += 1
            sub = git("write-tree",b"--prefix="+name+b"/").strip()
            assert target == sub
            leaves = git("ls-tree","-rz","--name-only",sub).split(b"\0")[:-1]
            assert [name+b"/"+p for p in leaves] == names[:k]
        else:
            assert k == 1 and names[0] == name
        names = names[k:]
    assert not data and not names
    print(f"{label:12} {len(paths):3} staged  {len(roots):3} groups  {dirs:3} directories")
    return dirs


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    git("init","-q","--object-format=sha1")
    oid = git("hash-object","-w","--stdin",data=b"staged").strip()
    total = compare("empty",[])
    total += compare("neighbors",[b"a.c",b"a/b",b"a/c",b"a0",b"ab",b"ab.c/d",b"a-/b"])
    total += compare("nested",[b"a/b/c",b"a/b/d",b"a/e",b"z/f",b"last"])
    total += compare("binary",[b"\xff/\x80",b"\xff/\xfe",b"\t\n/f",b"\xff.",b"\xff0"])
    total += compare("max name",[b"d"*255+b"/x",b"d"*255+b"/y"])
    total += compare("one group",[b"d/%03d"%i for i in range(128)])
    total += compare("singletons",[b"%03d"%i for i in range(128)])
    print(f"PASS 7 root listings and {total} Git subtree projections")
    p = subprocess.run(["/git/git","write-tree","--prefix=missing/"],capture_output=True)
    assert p.returncode and not p.stdout
    print("PASS absent prefix has no group and Git refuses it")
    for paths in ([b"a",b"a.c",b"a/b"],[b"a/x",b"a/x"],[b"b",b"a"],[b"x/"],[b"../x"],
                  [b".git/x"],[b"q//r"],[b"q\0r"],[b"%03d"%i for i in range(129)]):
        run(binary,data=packet(paths),status=2)
    run(binary,data=packet([b"x"])[:-1],status=2)
    print("PASS 10 conflicting, malformed or unsupported inputs refused")
