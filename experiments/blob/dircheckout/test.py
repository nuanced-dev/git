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


def run(tool,*args,status=0,data=b""):
    r = subprocess.run([sys.executable,"-B",here.parent/tool/"cli.py",*args],
                       cwd=repo,input=data,env=isolated,capture_output=True,timeout=240)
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
    names = run("dirfiles","--literal-pathspecs","ls-files","-z","--",prefix)
    assert names==git("ls-files","-z","--",prefix)
    assert len(names.split(b"\0"))==15 and added.encode() in names and removed.encode() not in names
    cmd = ["checkout-index","--prefix=out/","-z","--stdin"]
    out = repo/"out"
    for bad in (names[:-1], names+b"missing\0", names+decoder.encode()+b"\0", b"\0", b"a\0"*129):
        run("dircheckout",*cmd,data=bad,status=1)
        assert not out.exists()
    for p,end in [(b"b",b"\0"),(b"a",b"\n")]:
        try:
            cli.prepare(b"a",end,p,b"x")
        except subprocess.CalledProcessError:
            continue
        raise AssertionError("accepted wrong name or delimiter")
    out.symlink_to(repo/"blob")
    run("dircheckout",*cmd,data=names,status=1)
    assert out.is_symlink()
    out.unlink()
    print("PASS wrong name, delimiter, missing final path, duplicate, empty name, overflow and symlink refused")
    before = (repo/decoder).read_bytes()
    run("dircheckout",*cmd,data=names)
    def read(root):
        return {p.relative_to(root).as_posix():p.read_bytes() for p in root.rglob("*") if p.is_file()}
    actual = read(out)
    assert len(actual)==14 and actual[decoder]!=before and actual[decoder]==git("cat-file","blob",":"+decoder)
    assert actual[writer]==(repo/writer).read_bytes() and added in actual and removed not in actual
    run("dircheckout",*cmd,data=names,status=1)
    assert read(out)==actual and index.read_bytes()==saved and (repo/decoder).read_bytes()==before
    out.rename(repo/"candidate-output")
    assert git(*cmd,data=names)==b""
    assert actual==read(out)
    print("MATCH",len(names),"input bytes",len(actual),"files",sum(map(len,actual.values())),"output bytes")
    print("MATCH",decoder,len(actual[decoder]),"staged bytes versus",len(before),"working bytes")
    print("PASS staged addition included, removal and sibling excluded")
    print("PASS index and working decoder unchanged, overwrite refused")
