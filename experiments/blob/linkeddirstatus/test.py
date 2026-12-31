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

    compare("clean",{})
    (attached/outside).write_bytes(b"outside\n")
    (attached/query/"extra").write_bytes(b"untracked\n")
    compare("outside",{})
    (attached/a).write_bytes(b"first edit\n")
    (attached/c).write_bytes(b"nested edit\n")
    compare("nested",{a:b" M",c:b" M"})
    git("-C",attached,"add","--",a)
    compare("staged",{a:b"M ",c:b" M"})
    (attached/a).write_bytes(b"later draft\n")
    (attached/b).unlink()
    compare("mixed",{a:b"MM",b:b" D",c:b" M"})
    (attached/b).symlink_to(attached/a)
    run(attached,[query],128)
    (attached/b).unlink()
    run(attached,["blob/../trees/"],128)
    run(attached,["blob/trees"],128)
    saved = indexes[0].read_bytes()
    git("-C",attached,"update-index","--force-remove","--",b)
    run(attached,[query],128)
    indexes[0].write_bytes(saved)
    git("-C",attached,"add","--",query+"extra")
    run(attached,[query],128)
    indexes[0].write_bytes(saved)
    print("PASS symlink, invalid directory and staged membership changes refused")
    os.chdir(attached)
    line,rows = cli.root(),cli.listing()
    names = [a.encode(),c.encode()]
    records = [cli.observe(n,line,rows) for n in names]
    def probe(prefix,names,records,code):
        r = subprocess.run([here/"candidate"],input=cli.packet(prefix,line,names,records),capture_output=True)
        assert r.returncode==code and (not code or not r.stdout)
    prefix = query[:-1].encode()
    probe(prefix,names,records,0)
    probe(b"blob/tree",names,records,2)
    probe(prefix,names[::-1],records,2)
    probe(prefix,names[::-1],records[::-1],2)
    probe(prefix,names,records[:1],2)
    print("PASS partial prefix, mismatched names, reversed and missing records refused")
    assert [f.read_bytes() for f in indexes]==[saved,prior] and (repo/".git/HEAD").read_bytes()==primary
    assert (attached/a).read_bytes()==b"later draft\n" and not (attached/b).exists()
    print("PASS five Git comparisons with linked indexes preserved")
