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
    names = ["blob/"+p+"/src/lib.rt" for p in ("bigadd","bigremove","biginsert")]
    decoder = "blob/trees/src/lib.rt"
    kept = "blob/trees/main.rs"
    clean = "blob/trees/BUILD.bazel"
    for name in names:
        path = repo/name
        path.parent.mkdir(parents=True)
        path.write_bytes((here.parent/name[5:]).read_bytes())
        run("biginsert","--literal-pathspecs","add","--",name)
    for name in (decoder,kept,clean):
        path = repo/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(git("cat-file","blob","HEAD:"+name))
    (repo/names[1]).write_bytes(b"changed after staging\n")
    (repo/names[2]).unlink()
    (repo/decoder).write_bytes(b"keep working edits\n")
    run("bigremove","update-index","--force-remove","--",decoder)
    (repo/kept).write_bytes(b"working edit\n")
    state = {names[0]:"A ",names[1]:"AM",names[2]:"AD",decoder:"D ",kept:" M",clean:""}
    def observe():
        return {p:(repo/p).read_bytes() if (repo/p).exists() else None for p in state}
    before = observe()
    saved = index.read_bytes()
    reference.write_bytes(saved)
    count = git("ls-files","-sz").count(b"\0")
    assert count==2351
    print("SOURCE",count,"index entries, three additions and one staged removal")
    flags = ["--literal-pathspecs","status","--porcelain=v1","-z","--untracked-files=no","--no-renames","--"]
    args = flags+[clean,decoder,kept,*names,decoder,names[0]]
    actual = run("bigchanges",*args)
    expected = b"".join(state[p].encode()+b" "+p.encode()+b"\0" for p in sorted(state) if state[p])
    assert actual==oracle(*args)==expected,actual
    for p in sorted(state):
        print("MATCH",repr(state[p]) if state[p] else "clean",p)
    assert observe()==before and index.read_bytes()==saved
    print("PASS",len(actual),"bytes match Git, five ordered rows from eight arguments")
    print("PASS working edits and index preserved")
    for bits in (bytes([0,0]),bytes([1,0])):
        data = bytes([1,0,1,0,0,0,0])+bits+b"a"*40*bits[0]+b"p"
        r = subprocess.run([here/"candidate"],input=data,capture_output=True)
        assert r.returncode==2 and not r.stdout
    late = repo/kept
    late.unlink()
    late.symlink_to(reference)
    run("bigchanges",*args,status=128)
    late.unlink()
    late.write_bytes(before[kept])
    tree = repo/".git/objects"/new[:2]/new[2:]
    tree.write_bytes(b"invalid tree")
    run("bigchanges",*args,status=128)
    assert observe()==before and index.read_bytes()==saved
    print("PASS empty slots, contradictory deletion, late symlink and damaged HEAD tree refused")
