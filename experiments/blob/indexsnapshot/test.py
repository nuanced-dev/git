"""Read Git's index and compare staged data through an independent alternate index."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snapshot import project
from indexwrite.emit import render

for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]


def git(*args, data=b"", alternate=None):
    env = dict(os.environ, GIT_INDEX_VERSION="2")
    if alternate:
        env["GIT_INDEX_FILE"] = str(alternate)
    return subprocess.run(["/git/git",*args], input=data, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, check=True, env=env, timeout=30).stdout


def check(label):
    raw = index.read_bytes()
    listing = git("ls-files","--stage","-z")
    packets = bytearray()
    for row in listing.split(b"\0")[:-1]:
        fields, path = row.split(b"\t",1)
        mode, oid, stage = fields.split()
        assert (mode,stage) == (b"100644",b"0")
        packets += bytes.fromhex(oid.decode())+len(path).to_bytes(2,"big")+path
    actual = project(raw)
    assert actual == packets
    rebuilt = render(actual)
    assert project(rebuilt) == actual
    old, new = root/"old", root/"new"
    old.write_bytes(raw)
    new.write_bytes(rebuilt)
    assert git("ls-files","--stage","-z",alternate=new) == listing
    tree = git("write-tree",alternate=old)
    assert git("write-tree",alternate=new) == tree
    assert index.read_bytes() == raw
    print(f"{label:14} {len(raw):6} index bytes  {len(actual):6} packet bytes  {tree[:12].decode()}")
    return actual


def reject(raw):
    r = subprocess.run([sys.executable,driver],input=raw,capture_output=True)
    assert r.returncode == 2 and not r.stdout


driver = Path("snapshot.py").resolve()
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root/"repo").mkdir()
    os.chdir(root/"repo")
    git("init","-q","--object-format=sha1")
    index = Path(".git/index")
    git("read-tree","--empty")
    assert check("empty") == b""
    for p in [b"a",b"d.a",b"d/\xff\t\n",b"d/long",b"x"*255,b"y/"+b"z"*254]:
        os.makedirs(os.path.dirname(p) or b".",exist_ok=True)
        with open(p,"wb") as f:
            f.write(p+b"\0")
    git("add","--all")
    original = check("staged")
    Path("a").write_bytes(b"worktree")
    Path("d/long").unlink()
    assert check("unstaged") == original
    git("write-tree")
    assert b"TREE" in index.read_bytes()
    assert check("cache tree") == original
    git("add","a")
    assert check("restaged") != original
    git("update-index","--chmod=+x","a")
    reject(index.read_bytes())
    git("read-tree","--empty")
    oid = git("hash-object","-w","--stdin",data=b"x").strip()
    git("update-index","--index-info",data=b"100644 "+oid+b" 2\tconflict\n")
    reject(index.read_bytes())
    index.unlink()
    paths = [b"/".join([b"%03d"%j+b"x"*252]+[b"a"*255]*14+[b"b"*254]) for j in range(128)]
    git("update-index","-z","--index-info",data=b"".join(b"100644 "+oid+b"\t"+p+b"\0" for p in paths))
    assert len(check("maximum")) == 526848
    print("PASS 6 packet comparisons, stage listings and tree IDs")
    print("PASS unstaged edits ignored and staged replacement recovered")
    good = index.read_bytes()
    reject(good[:-1]+bytes([good[-1]^1]))
    body = good[:-21]+b"x"
    reject(body+hashlib.sha1(body).digest())
    reject(good[:19])
    reject(bytes((1<<20)+1))
    git("update-index","--add","--cacheinfo","100644,"+oid.decode()+",last")
    reject(index.read_bytes())
    print("PASS 7 malformed or unsupported indexes rejected without output")
