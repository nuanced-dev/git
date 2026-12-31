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


with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)/"candidate"
    base.mkdir()
    repo = base/"repo"
    repo.mkdir()
    git("init","-q","--template=","--object-format=sha1","-b","main")
    git("config","core.logAllRefUpdates","false")
    subprocess.run(["/git/git","unpack-objects","-q"],cwd=repo,
                   stdin=sys.stdin.buffer,check=True)
    old = "a63b22ed16404665f01c5fb49c7b5c1249312f4c"
    new = "d7e2f97d5415c4f43fcaa9e022a4cbfb16b4e983"
    empty = git("mktree").strip().decode()
    tip = commit(new,commit(old,commit(empty)))
    git("update-ref","refs/heads/main",tip)
    primary = (repo/".git/HEAD").read_bytes()
    import cli
    git("read-tree","HEAD")
    initial = (repo/".git/index").read_bytes()
    common = repo/".git"
    heads = common/"refs/heads"
    admin = common/"worktrees/review"
    root = base/"review"
    def setup(tool,*args):
        subprocess.run([sys.executable,"-B",here.parent/tool/"cli.py",*args],
                       cwd=repo,env=isolated,check=True)
    setup("pastbranch","branch","verified-git","HEAD~1")
    setup("linkedattach","worktree","add","--no-checkout","review","verified-git")
    parent = git("rev-parse","HEAD~1")
    line = tip+b"\n"
    assert parent!=line
    refs = git("show-ref")
    def metadata():
        return [p.read_bytes() for p in (root/".git",admin/"gitdir",admin/"commondir",admin/"HEAD")]
    before = metadata()
    def run(request):
        r = subprocess.run([sys.executable,"-B",here/"cli.py","rev-parse","--verify",request],
                           cwd=root,env=isolated,capture_output=True)
        return r.returncode,r.stdout
    def compare(name,expected,label):
        request = "refs/heads/"+name
        r = subprocess.run(["/git/git","rev-parse","--verify",request],cwd=root,capture_output=True)
        assert run(request)==(r.returncode,r.stdout)==((0,expected) if expected else (128,b""))
        print("MATCH",label,request,r.stdout.strip().decode() if expected else "exit 128")
    compare("main",line,"primary")
    compare("verified-git",parent,"attached")
    compare("missing",None,"absent")
    git("update-ref","refs/heads/main",parent.strip(),tip)
    compare("main",parent,"moved")
    git("update-ref","refs/heads/main",tip,parent.strip())
    compare("main",line,"restored")
    for request in ("main","refs/heads/../main","refs/heads/","refs/tags/main","refs/heads/a/b"):
        assert run(request)==(128,b"")
    fields = [before[0],before[1],os.fsencode(admin),os.fsencode(root/".git"),
              before[2],b"refs/heads/main",b"main"]
    assert subprocess.check_output([here/"candidate"],input=cli.packet(fields,line))==line
    for i,value in [(0,b""),(1,b"wrong\n"),(4,b"../\n"),(5,b"refs/tags/main"),
                    (5,b"refs/heads/mainx"),(6,b"verified-git")]:
        bad = fields.copy()
        bad[i] = value
        r = subprocess.run([here/"candidate"],input=cli.packet(bad,line),capture_output=True)
        assert (r.returncode,r.stdout)==(2,b"")
    print("PASS mismatched branch, namespace and links refused")
    path = heads/"bad"
    for data in (tip,line+b"\n",b"z"*40+b"\n",b"ref: refs/heads/main\n"):
        path.write_bytes(data)
        assert run("refs/heads/bad")==(128,b"")
    path.unlink()
    path.symlink_to(heads/"main")
    assert run("refs/heads/bad")==(128,b"") and path.is_symlink()
    path.unlink()
    print("PASS malformed lines and symlink refused")
    assert metadata()==before and git("show-ref")==refs
    assert (common/"HEAD").read_bytes()==primary and (common/"index").read_bytes()==initial
    assert not (admin/"index").exists()
    print("PASS primary HEAD, index and sibling metadata preserved")
