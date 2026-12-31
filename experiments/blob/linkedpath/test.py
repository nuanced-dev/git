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




def run(root,path,status=0):
    r = subprocess.run([sys.executable,"-B",here/"cli.py","show","HEAD:"+path],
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
    added = "blob/recursivetree/main.rs"

    def compare(root,path,status=0):
        expected = subprocess.run(["/git/git","show","HEAD:"+path],cwd=root,capture_output=True)
        assert expected.returncode==status,expected.stderr
        output = run(root,path,status)
        assert output==expected.stdout
        print("MATCH",root.name,path,status,len(output),"bytes")
        return output

    original = compare(attached,decoder)
    assert original==compare(detached,decoder) and len(original)>10000
    assert compare(attached,added)
    compare(detached,added,128)
    git("-C",attached,"read-tree","HEAD")
    file = attached/decoder
    file.parent.mkdir(parents=True)
    staged = original+b"\n// staged\n"
    file.write_bytes(staged)
    git("-C",attached,"add","--",decoder)
    file.write_bytes(staged+b"// working\n")
    index = repo/".git/worktrees/review/index"
    saved = index.read_bytes()
    assert git("-C",attached,"show",":"+decoder)==staged
    assert compare(attached,decoder)==original
    print("PASS HEAD, index and working file differ",len(original),len(staged),file.stat().st_size)
    parent = git("rev-parse","HEAD~1").strip()
    git("update-ref","refs/heads/verified-git",parent,tip)
    compare(attached,added,128)
    assert compare(attached,decoder)==original
    assert git("rev-parse","HEAD").strip()==tip and (repo/".git/HEAD").read_bytes()==primary
    assert index.read_bytes()==saved and file.read_bytes()==staged+b"// working\n"
    print("PASS moved branch loses newer file, primary and edits preserved")
    p = decoder.encode()
    prefix = old.encode()+b"\n"+len(p).to_bytes(2,"big")+p
    for request in (new.encode()+b":"+p,old.encode()+b"/"+p,old.encode()+b":"+p[:-1]+b"x"):
        r = subprocess.run([here/"candidate"],input=prefix+request,capture_output=True)
        assert r.returncode==2 and not r.stdout
    print("PASS wrong root, delimiter and final path byte refused")
    oid = git("rev-parse","HEAD:"+decoder).strip().decode()
    loose = repo/".git/objects"/oid[:2]/oid[2:]
    data = loose.read_bytes()
    loose.write_bytes(data[:-1])
    run(attached,decoder,128)
    loose.write_bytes(data)
    print("PASS truncated shared decoder blob refused without output")
