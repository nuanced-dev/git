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




def run(status=0):
    r = subprocess.run([sys.executable,"-B",here/"cli.py","branch","--show-current"],
                       cwd=repo,env=isolated,capture_output=True,timeout=240)
    assert r.returncode==status,r.stderr
    if status:
        assert not r.stdout
    return r.stdout


with tempfile.TemporaryDirectory() as tmp:
    repo = Path(tmp)
    git("init","-q","--template=","--object-format=sha1","-b","main")
    subprocess.run(["/git/git","unpack-objects","-q"],cwd=repo,
                   stdin=sys.stdin.buffer,check=True)
    old = "a63b22ed16404665f01c5fb49c7b5c1249312f4c"
    new = "d7e2f97d5415c4f43fcaa9e022a4cbfb16b4e983"
    empty = git("mktree").strip().decode()
    tip = commit(new,commit(old,commit(empty)))
    head = repo/".git/HEAD"

    def compare(label,expected):
        before = head.read_bytes()
        output = run()
        assert output==git("branch","--show-current")==expected
        assert head.read_bytes()==before
        print("MATCH",label,len(output),"bytes",repr(output))

    compare("unborn",b"main\n")
    git("update-ref","refs/heads/main",tip)
    compare("attached",b"main\n")
    git("update-ref","refs/tags/verified-git",tip)
    for name in ("verified-git","review-2","x","a"*63):
        git("update-ref","refs/heads/"+name,tip)
        git("symbolic-ref","HEAD","refs/heads/"+name)
        compare(name,name.encode()+b"\n")
    print("PASS tag with the same name leaves the branch visible")
    git("update-ref","--no-deref","HEAD",tip)
    compare("detached",b"")
    git("update-ref","--no-deref","HEAD",git("rev-parse","HEAD~1").strip())
    compare("detached-parent",b"")
    print("PASS detached at both public snapshots with zero output bytes")
    for bad in (b"",b"ref: refs/heads/\n",b"ref: refs/tags/main\n",
                b"ref: refs/heads/main",b"ref: refs/heads/main\nextra",
                b"ref: refs/heads/"+b"a"*64+b"\n",tip+b"\0",b"g"*40+b"\n"):
        head.write_bytes(bad)
        run(status=128)
    head.unlink()
    head.symlink_to("refs/heads/main")
    run(status=128)
    print("PASS eight invalid HEAD inputs and a symlink refused without output")
