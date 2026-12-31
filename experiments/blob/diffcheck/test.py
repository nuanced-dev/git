"""Compare whole-tree diff reports against Git in a disposable repository."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]
os.environ.update(GIT_EXEC_PATH="/git",GIT_CONFIG_NOSYSTEM="1",
                  GIT_CONFIG_GLOBAL="/dev/null",GIT_INDEX_VERSION="2")
driver = Path("diff.py").resolve()
binary = driver.with_name("candidate")


def run(*args,data=b"",status=0,idx=None):
    env = os.environ.copy()
    if idx:
        env["GIT_INDEX_FILE"] = str(idx)
    p = subprocess.run(args,input=data,env=env,capture_output=True,timeout=180)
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


for role in ("AUTHOR","COMMITTER"):
    for key,value in (("NAME","Test"),("EMAIL","test@example.org"),("DATE","1117148400 +0000")):
        os.environ[f"GIT_{role}_{key}"] = value


def commit(tree,*parents):
    args = [arg for p in parents for arg in ("-p",p)]
    return git("commit-tree",tree,*args,"-m","fixture").strip()


def args(n):
    return ["diff","--name-status","-z","--no-renames",f"HEAD~{n}","HEAD"]


def compare(n):
    result = run(sys.executable,driver,*args(n))
    assert result == git(*args(n)), result
    return result


def row(a,b,c,p):
    return bytes([len(a),len(b),c])+len(p).to_bytes(2,"big")+a+b+p


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    os.chdir(root)
    git("init","-q","--template=","--object-format=sha1","-b","main","repo")
    os.chdir(root/"repo")
    a,b,z = [git("hash-object","-w","--stdin",data=x).strip() for x in (b"a",b"b",b"\0z")]
    raw = b"dir/:\t\xff\n"
    base = commit(make([]))
    first = commit(make([(a,b"a"),(a,b"a.c"),(b,b"gone"),(a,raw)]),base)
    side = commit(make([(b,raw)]),base)
    merge = commit(make([(b,b"a/b"),(a,b"a.c"),(b,raw),(z,b"z")]),first,side)
    git("update-ref","refs/heads/main",merge)
    Path("z").write_bytes(b"staged")
    git("add","z")
    Path("z").write_bytes(b"later")
    index = Path(".git/index").read_bytes()
    assert compare(1) == b"D\0a\0A\0a/b\0M\0"+raw+b"\0D\0gone\0A\0z\0"
    assert compare(0) == b""
    assert compare(2)
    assert Path(".git/index").read_bytes() == index and Path("z").read_bytes() == b"later"
    print("PASS mixed, clean and empty-base reports agree with Git")
    print("PASS file to directory, raw names and later edits")
    obj = Path(".git/objects")/z[:2].decode()/z[2:].decode()
    saved = obj.read_bytes()
    obj.unlink()
    run(sys.executable,driver,*args(1),status=128)
    obj.write_bytes(b"bad")
    run(sys.executable,driver,*args(1),status=128)
    obj.write_bytes(saved)
    print("PASS missing or damaged last blob emits no partial rows")
    git("update-ref","--no-deref","HEAD",first)
    assert compare(1)
    run(sys.executable,driver,*args(2),status=128)
    git(*args(2),status=128)
    print("PASS detached comparison and past-root exit 128 match Git")

    def source(entries):
        return bytes([len(entries)])+b"".join(
            oid+len(p).to_bytes(2,"big")+p for p,oid in entries)

    def snapshot(commit):
        pairs = []
        for entry in git("ls-tree","-rz",commit).split(b"\0")[:-1]:
            meta,p = entry.split(b"\t",1)
            pairs.append((p,meta.split()[2]))
        return pairs

    old,new = snapshot(first),snapshot(merge)
    prefix = source(old)+source(new)
    deletion = row(a,b"",68,b"a")
    clean = row(a,a,0,b"a.c")
    added = row(b"",b,65,b"a/b")
    change = row(a,b,77,raw)
    rest = row(b,b"",68,b"gone")+row(b"",z,65,b"z")
    good = deletion+clean+added+change+rest
    expected = git("diff","--name-status","-z","--no-renames",first,merge)
    assert run(binary,data=prefix+good) == expected
    for bad in (good.replace(clean,b""),good.replace(change,row(b,a,77,raw)),
                good.replace(clean,row(z,z,0,b"a.c")),good.replace(added,row(b"",a,65,b"a/b")),
                good.replace(deletion,row(z,b"",68,b"a")),good+row(b"",b"",0,b"zz"),
                good.replace(change,row(a,b,77,b"different")),good.replace(clean,clean*2),
                good.replace(added,b""),good[:-1]):
        run(binary,data=prefix+bad,status=2)
    for bad in (source(old[::-1])+source(new),source(old)+source(new[:-1]),source(new)+source(old)):
        run(binary,data=bad+good,status=2)
    print("PASS Git snapshots reject 13 changes including ID swaps and a dropped clean row")
    paths = [b"/".join([b"x"*255]*15+[b"y"*251+b"%03d"%i]) for i in range(256)]
    old,new = [(p,a) for p in paths[:128]],[(p,b) for p in paths[128:]]
    packet = source(old)+source(new)
    packet += b"".join(row(a,b"",68,p) for p,_ in old)+b"".join(row(b"",b,65,p) for p,_ in new)
    assert run(binary,data=packet) == b"".join(
        (b"D" if i<128 else b"A")+b"\0"+p+b"\0" for i,p in enumerate(paths))
    assert run(binary,data=bytes(2)) == b""
    run(binary,data=source(old+new[:1])+bytes(1),status=2)
    print("PASS empty snapshots, 256 maximum paths and rejection above 128 per side")
