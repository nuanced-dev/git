"""Check snapshots against Git's raw tree bodies in a disposable repository."""
from diff import prefix, source, packet, prepare, proposal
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


for role in ("AUTHOR","COMMITTER"):
    for key,value in (("NAME","Test"),("EMAIL","test@example.org"),("DATE","1117148400 +0000")):
        os.environ[f"GIT_{role}_{key}"] = value


def commit(tree,*parents):
    args = [arg for p in parents for arg in ("-p",p)]
    return git("commit-tree",tree,*args,"-m","fixture").strip()


def report(selector,status=0):
    return run("python3",here/"diff.py",selector,status=status)


def compare(n):
    selector = f"HEAD~{n}"
    expected = git("diff","--no-renames","--name-status","-z",selector,"HEAD","--")
    assert report(selector)==expected
    return expected


def pair(before,after):
    left,x = source(objects,before)
    right,y = source(objects,after)
    a,b = prepare(objects,x),prepare(objects,y)
    return left+right+packet(a)+packet(b)+proposal(a[1],b[1])


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    git("init","-q","--template=","--object-format=sha1")
    a,b = [git("hash-object","-w","--stdin",data=data).strip() for data in (b"abc",bytes(range(256)))]
    empty = make([])
    left = make([(0,b"gone",a),(0,b"same",b),(0,b"z\t\n",a)])
    right = make([(0,b"same",b),(0,b"z\t\n",b),(0,b"\xff",a)])
    old = make([(0,b"a.c",a),(1,b"a",left),(0,b"a0",b),(1,b"shared",left)])
    new = make([(0,b"a.c",b),(1,b"a",right),(0,b"a0",b),(1,b"shared",left)])
    root = commit(empty)
    first = commit(old,root)
    other = commit(new,root)
    merge = commit(new,first,other)
    git("update-ref","HEAD",merge)
    assert compare(1)==b"M\0a.c\0D\0a/gone\0M\0a/z\t\n\0A\0a/\xff\0"
    assert compare(0)==b""
    compare(2)
    print("PASS merge, zero distance and root match Git")
    chain,chosen,tip = prefix(Path(".git"),"HEAD~1")
    assert (chosen,tip)==(first,merge)
    good = pair(first,merge)
    assert run(checker,data=chain+good)==compare(1)
    for bad in (chain+pair(other,merge),chain+pair(root,merge),chain+pair(first,other),
                chain[:-1]+good,chain+good[:-1],chain+good+b"x"):
        assert not run(checker,data=bad,status=2)
    print("PASS second parent, root, wrong tip and three framing faults refused")
    for selector in ("HEAD~3","HEAD~32","HEAD~01","HEAD^2","HEAD~-1"):
        assert not report(selector,2)
    print("PASS past root and four unsupported selectors refused")
    child = commit(new,merge)
    git("update-ref","--no-deref","HEAD",child)
    assert compare(1)==b""
    actual = compare(2)
    assert actual.count(b"\0")==8
    compare(3)
    print("PASS detached HEAD and identical trees match Git")
    # Redirect the merge's first parent to its second parent. The proposed
    # endpoints and empty diff are internally consistent with that false edge.
    legacy = here.parent/"historydiff"/"candidate"
    rows,frames = [],[]
    for oid in (child,merge,other):
        body = git("cat-file","commit",oid)
        if oid == merge:
            assert body.count(first)==1
            body = body.replace(first,other)
        rows.append(oid+len(body).to_bytes(2,"big")+body)
        record,_ = source(objects,oid)
        raw = record[123:]
        frames.append(record[42:123]+len(raw).to_bytes(2,"big")+raw)
    tail = pair(other,child)
    assert run(legacy,data=b"\2"+b"".join(rows)+tail)==b""
    forged = b"\2"+b"".join(x+y for x,y in zip(rows,frames))+tail
    assert not run(checker,data=forged,status=2)
    print("PASS redirected middle parent refused before a false empty diff")
    valid,_,_ = prefix(Path(".git"),"HEAD~2")
    normal = pair(first,child)
    assert run(checker,data=valid+normal)==actual
    assert valid.count(frames[1])==1
    for replacement in (frames[0],frames[2],b"",frames[1][:-1]):
        assert not run(checker,data=valid.replace(frames[1],replacement)+normal,status=2)
    print("PASS four missing, truncated or substituted middle frames refused")
    last = Path(objects)/right[:2].decode()/right[2:].decode()
    last.write_bytes(b"broken")
    assert not report("HEAD~2",2)
    print("PASS corrupt subtree leaves stdout empty")
