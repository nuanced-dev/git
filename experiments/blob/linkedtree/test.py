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




def run(root,status=0):
    r = subprocess.run([sys.executable,"-B",here/"cli.py","rev-parse","--verify","HEAD^{tree}"],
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

    def compare(root,expected):
        admin = repo/".git/worktrees"/root.name
        files = (root/".git",admin/"gitdir",admin/"HEAD",admin/"commondir")
        before = [x.read_bytes() for x in files]
        output = run(root)
        assert output==git("-C",root,"rev-parse","--verify","HEAD^{tree}")==expected
        assert [x.read_bytes() for x in files]==before
        assert git("rev-parse","--verify","HEAD^{tree}")==new.encode()+b"\n"
        print("MATCH",root.name,len(output),"bytes",repr(output))

    parent = git("rev-parse","HEAD~1").strip()
    compare(attached,new.encode()+b"\n")
    compare(detached,old.encode()+b"\n")
    git("update-ref","refs/heads/verified-git",parent,tip)
    compare(attached,old.encode()+b"\n")
    print("PASS shared branch move observed while main stays at tip")
    admin = repo/".git/worktrees/prior"
    def loose(oid):
        return repo/".git/objects"/oid[:2]/oid[2:]

    path = loose(parent.decode())
    saved = path.read_bytes()
    path.write_bytes(loose(tip.decode()).read_bytes())
    run(detached,128)
    run(attached,128)
    path.write_bytes(saved)
    tree = loose(old)
    tree.rename(tree.with_suffix(".saved"))
    run(attached,128)
    tree.with_suffix(".saved").rename(tree)
    tree_bytes = tree.read_bytes()
    tree.write_bytes(tree_bytes[:-1])
    run(detached,128)
    tree.write_bytes(tree_bytes)
    print("PASS substituted commit, missing tree and truncated tree refused")
    git("-C",detached,"symbolic-ref","HEAD","refs/heads/new-topic")
    run(detached,128)
    missing = subprocess.run(["/git/git","rev-parse","--verify","HEAD^{tree}"],cwd=detached,capture_output=True)
    assert missing.returncode==128 and not missing.stdout
    print("PASS unborn branch returns 128 with empty stdout in both")
    git("-C",detached,"update-ref","HEAD",tip)
    compare(detached,new.encode()+b"\n")
    for target,bad in [(detached/".git",(attached/".git").read_bytes()),
                       (admin/"gitdir",os.fsencode(attached/".git")+b"\n"),
                       (admin/"commondir",b"../other\n"),
                       (admin/"HEAD",b"ref: refs/tags/main\n")]:
        original = target.read_bytes()
        target.write_bytes(bad)
        run(detached,128)
        target.write_bytes(original)
    print("PASS forged forward link, backlink, common directory and HEAD refused")
    marker = detached/".git"
    marker.rename(detached/"saved")
    marker.symlink_to("saved")
    run(detached,128)
    assert (repo/".git/HEAD").read_bytes()==primary
    print("PASS symlink refused and primary HEAD still names main")
