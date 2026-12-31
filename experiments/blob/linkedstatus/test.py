import os
from pathlib import Path
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]
os.environ.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null",
                  GIT_INDEX_VERSION="2", GIT_EXEC_PATH="/git")
for role in ("AUTHOR","COMMITTER"):
    for key,value in (("NAME","Test"),("EMAIL","test@example.org"),("DATE","1117148400 +0000")):
        os.environ[f"GIT_{role}_{key}"] = value
isolated = dict(os.environ, PATH="/nonexistent")
del isolated["GIT_EXEC_PATH"]


def git(*args,data=b""):
    return subprocess.run(["/git/git",*args],cwd=repo,input=data,
                          capture_output=True,check=True).stdout


def commit(root,*parents):
    args = [x for parent in parents for x in ("-p",parent)]
    return git("commit-tree",root,*args,data=b"snapshot\n").strip()




flags = ["--literal-pathspecs","status","--porcelain=v1","-z","--untracked-files=no","--"]
os.environ["GIT_OPTIONAL_LOCKS"] = "0"

def run(root,path,status=0):
    r = subprocess.run([sys.executable,"-B",here/"cli.py",*flags,path],
                       cwd=root,env=isolated,capture_output=True,timeout=240)
    assert r.returncode==status,r.stderr
    if status:
        assert not r.stdout
    return r.stdout


with tempfile.TemporaryDirectory() as tmp:
    repo = Path(tmp)/"repo"
    repo.mkdir()
    git("init","-q","--template=","--object-format=sha1","-b","main")
    subprocess.run(["/git/git","unpack-objects","-q"],cwd=repo,
                   stdin=sys.stdin.buffer,check=True)
    old = "a63b22ed16404665f01c5fb49c7b5c1249312f4c"
    new = "d7e2f97d5415c4f43fcaa9e022a4cbfb16b4e983"
    empty = git("mktree").strip().decode()
    tip = commit(new,commit(old,commit(empty)))
    git("update-ref","refs/heads/main",tip)
    primary = (repo/".git/HEAD").read_bytes()
    attached = Path(tmp)/"review"
    detached = Path(tmp)/"prior"
    git("worktree","add","--no-checkout","-b","verified-git",attached,"HEAD")
    git("worktree","add","--no-checkout","--detach",detached,"HEAD~1")
    print("SOURCE two Git worktrees at adjacent public experiments snapshots")

    decoder = "blob/trees/src/lib.rt"
    indexes = [repo/".git/worktrees"/r.name/"index" for r in (attached,detached)]
    for checkout in (attached,detached):
        git("-C",checkout,"read-tree","HEAD")
        git("-C",checkout,"checkout-index","--",decoder)
    prior = indexes[1].read_bytes()
    file = attached/decoder
    original = file.read_bytes()

    def compare(checkout,xy):
        before = [p.read_bytes() for p in indexes]
        expected = git("-C",checkout,*flags,decoder)
        actual = run(checkout,decoder)
        assert actual==expected==(xy+b" "+decoder.encode()+b"\0" if xy else b""),(actual,expected)
        assert before==[p.read_bytes() for p in indexes]
        print("MATCH",checkout.name,repr(actual))

    compare(attached,b"")
    compare(detached,b"")
    file.write_bytes(original+b"\n// staged\n")
    compare(attached,b" M")
    git("-C",attached,"add","--",decoder)
    compare(attached,b"M ")
    file.write_bytes(original)
    compare(attached,b"MM")
    compare(detached,b"")
    print("PASS restored working bytes still differ from the staged edit")
    file.unlink()
    compare(attached,b"MD")
    file.symlink_to(detached/decoder)
    run(attached,decoder,128)
    file.unlink()
    staged = indexes[0].read_bytes()
    indexes[0].write_bytes(staged[:-1]+bytes([staged[-1]^1]))
    run(attached,decoder,128)
    indexes[0].write_bytes(staged)
    print("PASS symlink and bad linked index checksum refused")
    p = decoder.encode()
    line = new.encode()+b"\n"
    row = git("-C",attached,"ls-files","-sz","--",decoder)
    packet = line+row[7:47]+len(p).to_bytes(2,"big")+p+new.encode()+b":"+p+row
    for offset in (41,83+len(p),-2):
        bad = bytearray(packet)
        bad[offset] ^= 1
        r = subprocess.run([here/"candidate"],input=bad,capture_output=True)
        assert r.returncode==2 and not r.stdout
    print("PASS wrong staged ID, root and row path refused")
    assert indexes[1].read_bytes()==prior and (detached/decoder).read_bytes()==original
    assert (repo/".git/HEAD").read_bytes()==primary
    print("PASS status preserves both indexes and the sibling stays clean")
