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




os.environ["GIT_OPTIONAL_LOCKS"] = "0"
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
    git("read-tree","HEAD")
    for checkout in (attached,detached):
        git("-C",checkout,"read-tree","HEAD")
    admin = repo/".git/worktrees"
    indexes = [repo/".git/index",admin/"review/index",admin/"prior/index"]
    def check(root,rev,label,counts):
        args = ["diff","--cached","--name-status","-z","--no-renames",rev]
        before = [p.read_bytes() for p in indexes]
        expected = git("-C",root,*args)
        out = subprocess.check_output([sys.executable,"-B",here/"cli.py",*args],
                                      cwd=root,env=isolated,timeout=300)
        assert out==expected and before==[p.read_bytes() for p in indexes]
        codes = out.split(b"\0")[:-1:2]
        totals = tuple(codes.count(c) for c in (b"A",b"M",b"D"))
        assert totals==counts,totals
        print("MATCH",label,rev,len(out),"bytes",totals[0],"added",totals[1],"modified",totals[2],"deleted")

    p,h = b"site/build.mjs",git("rev-parse","HEAD:site/build.mjs").strip()
    raw = b"100644 "+h+b" 0\t"+p+b"\0"
    def batch(line,root,stage):
        return cli.batch(line,root,b"",[],[(p,h)],stage,cli.row(p,b"",h))
    line = new.encode()+b"\n"
    assert batch(line,new.encode(),raw)==b"A\0"+p+b"\0"
    for args in [(line,old.encode(),raw),(line[:-1]+b" ",new.encode(),raw),
                 (line,new.encode(),raw[:-2]+b"x\0"),(line,new.encode(),raw+raw)]:
        try:
            batch(*args)
        except subprocess.CalledProcessError as err:
            assert err.returncode==2 and not err.output
        else:
            raise AssertionError("accepted forged input")
    print("PASS wrong traversal root, missing LF, altered path and duplicate row refused")
    print("SOURCE review and prior index entries",*[len(git("-C",r,"ls-files","-z").split(b"\0"))-1 for r in (attached,detached)])
    check(attached,"HEAD~1","forward",(13,2,0))
    check(attached,"HEAD~0","clean",(0,0,0))
    git("-C",attached,"read-tree","HEAD~1")
    check(attached,"HEAD~0","reverse",(0,2,13))
    check(detached,"HEAD~0","detached",(0,0,0))
    assert git("rev-parse","HEAD").strip()==tip and (repo/".git/HEAD").read_bytes()==primary
    print("PASS all comparisons preserved three indexes and primary HEAD")
