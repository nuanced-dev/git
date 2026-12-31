import os
from pathlib import Path
import subprocess
import sys
import tempfile
import hashlib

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


import cli


def run(tool,*args,status=0):
    r = subprocess.run([sys.executable,"-B",here.parent/tool/"cli.py",*args],
                       cwd=repo,env=isolated,capture_output=True,timeout=240)
    assert r.returncode==status,r.stderr
    if status:
        assert not r.stdout
    return r.stdout


def oracle(*args):
    return subprocess.run(["/git/git",*args],cwd=repo,check=True,capture_output=True,
                          env=dict(os.environ,GIT_INDEX_FILE=str(reference))).stdout


with tempfile.TemporaryDirectory() as tmp:
    repo = Path(tmp)
    git("init","-q","--template=","--object-format=sha1","-b","main")
    subprocess.run(["/git/git","unpack-objects","-q"],cwd=repo,
                   stdin=sys.stdin.buffer,check=True)
    old = "a63b22ed16404665f01c5fb49c7b5c1249312f4c"
    new = "d7e2f97d5415c4f43fcaa9e022a4cbfb16b4e983"
    empty = git("mktree").strip().decode()
    tip = commit(new,commit(old,commit(empty)))
    git("update-ref","refs/heads/main",tip)
    index = repo/".git/index"
    run("bigindex","read-tree","HEAD")
    initial = index.read_bytes()
    reference = repo/".git/oracle"
    reference.write_bytes(initial)
    prefix = "blob/trees"
    paths = git("ls-files","-z","--",prefix).split(b"\0")[:-1]
    assert len(paths)==14
    git("checkout-index","--",*paths)
    assert index.read_bytes()==initial
    print("SOURCE",len(paths),"decoder package files in",len(git("ls-files","-z").split(b"\0"))-1,"entries")
    decoder = prefix+"/src/lib.rt"
    writer = prefix+"/main.rs"
    removed = prefix+"/play.py"
    added = prefix+"/src/new.rt"
    sibling = prefix+"uffix/src/lib.rt"
    def edit(name):
        path = repo/name
        path.write_bytes(path.read_bytes()+b"\n// local edit\n")
    edit(decoder)
    edit(writer)
    run("bigadd","--literal-pathspecs","add","--",writer)
    run("bigremove","update-index","--force-remove","--",removed)
    for name in (added,sibling):
        path = repo/name
        path.parent.mkdir(exist_ok=True,parents=True)
        path.write_bytes((here.parent/"bigadd/src/lib.rt").read_bytes())
        run("biginsert","--literal-pathspecs","add","--",name)
    saved = index.read_bytes()
    reference.write_bytes(saved)
    selected = (set(paths)-{removed.encode()}) | {added.encode()}
    for mode in ("-z","-sz"):
        flags = ["--literal-pathspecs","ls-files",mode,"--"]
        for queries,want in [([prefix],selected),([prefix+"/"],selected),
                             ([prefix+"/src",decoder,writer],{decoder.encode(),added.encode(),writer.encode()}),
                             ([sibling],{sibling.encode()}),([removed],set()),([prefix+"s"],set()),
                             (["blob"],None)]:
            actual = run("dirfiles",*flags,*queries)
            assert actual==oracle(*flags,*queries)
            names = [r[50:] if mode=="-sz" else r for r in actual.split(b"\0")[:-1]]
            if want is not None:
                assert names==sorted(want)
            assert index.read_bytes()==saved
            print("MATCH",mode,",".join(queries),len(names),"rows",len(actual),"bytes")
    index.write_bytes(saved[:-1]+bytes([saved[-1]^1]))
    run("dirfiles",*flags,prefix,status=128)
    index.write_bytes(saved)
    print("PASS sibling excluded, overlapping literals deduplicated, corrupt index refused")
    assert cli.select([b"a"],[b"a/x\t\n\xff"])==[b"a/x\t\n\xff"]
    assert cli.select([b"a"],[b"a",b"a/b",b"a.b",b"ab",b"a/\xff"])==[b"a",b"a/b",b"a/\xff"]
    assert cli.select([b"a/"],[b"a",b"a/b",b"ab"])==[b"a/b"]
    assert cli.select([b"a"*4094],[b"a"*4094])==[b"a"*4094]
    for bad in (b"../outside",b"/abs",b"a//",b"",b"a/./b"):
        try:
            cli.select([bad],[b"a/b"])
        except ValueError:
            continue
        raise AssertionError(bad)
    print("PASS exact file, directory-only, raw byte, long prefix and invalid path controls")
