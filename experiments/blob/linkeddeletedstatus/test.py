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




flags = ["--literal-pathspecs","status","--porcelain=v1","-z","--untracked-files=no","--no-renames","--"]
os.environ["GIT_OPTIONAL_LOCKS"] = "0"

def run(root,paths,status=0):
    r = subprocess.run([sys.executable,"-B",here/"cli.py",*flags,*paths],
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

    import cli
    query = "blob/trees/"
    a,b,c = "blob/trees/main.rs","blob/trees/read.rs","blob/trees/src/lib.rt"
    outside = "blob/recursivetree/main.rs"
    indexes = [repo/".git/worktrees"/r.name/"index" for r in (attached,detached)]
    for checkout in (attached,detached):
        git("-C",checkout,"read-tree","HEAD")
    paths = git("-C",attached,"ls-files","-z","--",query).split(b"\0")[:-1]
    assert len(paths)==14
    git("-C",attached,"checkout-index","--",*paths,outside)
    prior = indexes[1].read_bytes()
    print("SELECT",len(paths),"tracked files under",query)
    def compare(label,states):
        before = [p.read_bytes() for p in indexes]
        expected = b"".join(xy+b" "+name.encode()+b"\0" for name,xy in sorted(states.items()))
        result = run(attached,[query])
        assert result==git("-C",attached,*flags,query)==expected,(result,expected)
        assert before==[p.read_bytes() for p in indexes]
        print("MATCH",label,repr(expected))

    (attached/outside).write_bytes(b"outside\n")
    (attached/a).write_bytes(b"first edit\n")
    git("-C",attached,"add","--",a)
    (attached/a).write_bytes(b"later draft\n")
    (attached/c).write_bytes(b"nested edit\n")
    original = (attached/b).read_bytes()
    git("-C",attached,"update-index","--force-remove","--",b)
    states = {a:b"MM",b:b"D ",c:b" M"}
    compare("retained",states)
    assert (attached/b).read_bytes()==original
    (attached/b).write_bytes(b"ignored new draft\n")
    compare("rewritten",states)
    assert (attached/b).read_bytes()==b"ignored new draft\n"
    (attached/b).unlink()
    compare("absent",states)
    git("-C",attached,"update-index","--force-remove","--",c)
    states[c] = b"D "
    compare("nested",states)
    saved = indexes[0].read_bytes()
    git("-C",attached,"update-index","--force-remove","--",*paths)
    compare("all",{p.decode():b"D " for p in paths})
    indexes[0].write_bytes(saved)
    (attached/query/"extra").write_bytes(b"addition\n")
    git("-C",attached,"add","--",query+"extra")
    run(attached,[query],128)
    indexes[0].write_bytes(saved)
    run(attached,["blob/../trees/"],128)
    run(attached,["blob/trees"],128)
    print("PASS staged addition and invalid directory refused")
    os.chdir(attached)
    line = cli.root()
    prefix,path = query[:-1].encode(),b.encode()
    names = cli.select([query.encode()]).split(b"\0")[:-1]
    good = cli.deletion(prefix,line,path,names)
    assert subprocess.check_output([here/"candidate"],input=good)==b"D  "+path+b"\0"
    for bad in (cli.deletion(prefix,line,path,names+[path]),
                cli.deletion(b"blob/tree",line,path,names),
                good.replace(line[:40]+b":",b"0"*40+b":"),
                good[:-1],good+b"!"):
        r = subprocess.run([here/"candidate"],input=bad,capture_output=True)
        assert (r.returncode,r.stdout)==(2,b"")
    print("PASS present path, partial prefix, wrong root and malformed packets refused")
    assert [f.read_bytes() for f in indexes]==[saved,prior] and (repo/".git/HEAD").read_bytes()==primary
    assert (attached/a).read_bytes()==b"later draft\n" and not (attached/b).exists()
    assert (attached/c).read_bytes()==b"nested edit\n"
    print("PASS five Git comparisons including all 14 deletions with indexes preserved")
