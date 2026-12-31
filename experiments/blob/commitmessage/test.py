"""Cross-check exact message bytes against pinned Git in a disposable repository."""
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


def packet(oid, raw, msg):
    digest = hashlib.sha1(raw).hexdigest().encode()
    return oid + oid[:2]+b"/"+oid[2:] + digest + len(msg).to_bytes(2,"big")+msg+raw


def check(data, ok=False):
    p = subprocess.run([binary],input=data,capture_output=True,timeout=30)
    assert p.returncode == (0 if ok else 2) and not p.stdout, (p.returncode,p.stderr[:200])


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    git("init","-q","--template=","--object-format=sha1","-b","main")
    tree = git("mktree").strip()
    parent = git("commit-tree",tree,"-m","root").strip()
    messages = [b"", b"child", b"child\n", b"child\n\n", b"child \n",
                b"child\r\n", b"child\n\nbody\n", b"child\n\nbody\n\nnext\n"]
    headers = set()
    ids = []
    for msg in messages:
        oid = git("commit-tree",tree,"-p",parent,data=msg).strip()
        ids.append(oid)
        raw = frame(oid)
        body = git("cat-file","commit",oid)
        assert raw == b"commit "+str(len(body)).encode()+b"\0"+body
        header,actual = body.split(b"\n\n",1)
        headers.add(header)
        assert actual == msg
        for proposed in messages:
            check(packet(oid,raw,proposed), proposed == actual)
    assert len(headers)==1 and len(set(ids))==8
    print("PASS 8 Git commits with identical headers and distinct message bytes")
    print("PASS 8 exact matches and 56 cross-message refusals")
    prefix = header+b"\n\n"
    for msg,ok in [(bytes(range(1,256)),True),(b"x"*(9999-len(prefix)),True),
                   (b"x"*(10000-len(prefix)),False),(b"child\0hidden",False)]:
        body = prefix+msg
        oid = git("hash-object","--literally","-w","-t","commit","--stdin",data=body).strip()
        assert git("cat-file","commit",oid)==body
        check(packet(oid,frame(oid),msg),ok)
    print("PASS bytes 1 through 255 and 9999-byte body accepted")
    print("PASS embedded NUL and 10000-byte body refused")
    raw = frame(ids[1])
    good = packet(ids[1],raw,b"child")
    check(packet(ids[2],raw,b"child"))
    check(packet(tree,frame(tree),b""))
    check(packet(ids[1],raw[:-1],b"child"))
    for i in (40,81):
        check(good[:i]+b"g"+good[i+1:])
    check(good+b"x")
    print("PASS wrong ID, tree, truncation, bad path, bad digest and suffix refused")
