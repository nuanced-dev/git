"""Cross-check author and committer values against pinned Git in a disposable repository."""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import zlib

binary = Path("candidate").resolve()
for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]
os.environ.update(GIT_EXEC_PATH="/git", GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1")
for role in ("AUTHOR","COMMITTER"):
    for key,value in (("NAME","Test"),("EMAIL","test@example.org"),("DATE","1117148400 +0000")):
        os.environ[f"GIT_{role}_{key}"] = value


def git(*args, data=b""):
    return subprocess.run(["/git/git",*args],input=data,capture_output=True,check=True).stdout


def frame(oid):
    h = oid.decode()
    return zlib.decompress((Path(".git/objects") / h[:2] / h[2:]).read_bytes())


def packet(oid, raw, a, c):
    digest = hashlib.sha1(raw).hexdigest().encode()
    return oid + oid[:2]+b"/"+oid[2:] + digest + bytes([len(a),len(c)]) + a + c + raw


def check(data, ok=False):
    p = subprocess.run([binary],input=data,capture_output=True,timeout=30)
    assert p.returncode == (0 if ok else 2) and not p.stdout, (p.returncode,p.stderr[:200])


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    git("init","-q","--template=","--object-format=sha1","-b","main")
    tree = git("mktree").strip()
    parent = git("commit-tree",tree,"-m","root").strip()
    author = ("A Lee","author@example.org","1117148400 +0530")
    committer = ("C Lee","commit@example.org","1117148500 -0700")
    pairs = [(author,committer),(committer,author)]
    for side in (0,1):
        for i,value in enumerate(("Other","other@example.org","1117148600 +0000")):
            pair = [author,committer]
            values = list(pair[side])
            values[i] = value if i != 2 else value[:10]+values[i][10:]
            pair[side] = tuple(values)
            pairs.append(tuple(pair))
        pair = [author,committer]
        name,mail,date = pair[side]
        pair[side] = (name,mail,date[:10]+" +0000")
        pairs.append(tuple(pair))

    def ident(role, values):
        for k,v in zip(("NAME","EMAIL","DATE"),values):
            os.environ[f"GIT_{role}_{k}"] = v
        return ("%s <%s> %s" % values).encode()

    cases = []
    prefix = b"tree "+tree+b"\nparent "+parent+b"\n"
    def body(a,c):
        return prefix+b"author "+a+b"\ncommitter "+c+b"\n\nchild\n"

    for first,second in pairs:
        a,c = ident("AUTHOR",first),ident("COMMITTER",second)
        oid = git("commit-tree",tree,"-p",parent,"-m","child").strip()
        assert git("cat-file","commit",oid) == body(a,c)
        cases.append((oid,frame(oid),a,c))
    assert len({case[0] for case in cases}) == 10
    print("PASS 10 Git commits share the same tree, parent and message")
    for oid,raw,a,c in cases:
        for _,_,x,y in cases:
            check(packet(oid,raw,x,y), (a,c)==(x,y))
    print("PASS 10 exact pairs accepted and 90 mismatches refused")
    print("PASS swapped roles and changes to names, emails, seconds and zones detected")

    for a,c,ok in [(b"x"*255,b"y"*255,True),(b"x",b"y",True),
                   (b"",b"y",False),(b"x",b"",False),(b"x\0y",b"y",False),
                   (b"x",b"y\nz",False),(b"x"*256,b"y",False),(b"x",b"y"*256,False)]:
        oid = git("hash-object","--literally","-w","-t","commit","--stdin",data=body(a,c)).strip()
        assert git("cat-file","commit",oid)==body(a,c)
        check(packet(oid,frame(oid),a[:255],c[:255]),ok)
    print("PASS opaque 1 and 255 byte values accepted, six invalid cases refused")
    oid,raw,a,c = cases[0]
    good = packet(oid,raw,a,c)
    check(packet(cases[1][0],raw,a,c))
    check(packet(tree,frame(tree),a,c))
    for i in (40,81):
        check(good[:i]+b"g"+good[i+1:])
    check(good[:-1])
    check(good+b"x")
    print("PASS wrong ID, tree, bad path, bad digest, truncation and suffix refused")
