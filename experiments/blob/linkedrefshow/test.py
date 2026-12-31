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
    def run(arg):
        r = subprocess.run([sys.executable,"-B",here/"cli.py","show",arg],
                           cwd=root,env=isolated,capture_output=True,timeout=120)
        return r.returncode,r.stdout
    def compare(branch,path,label,code=0):
        arg = "refs/heads/"+branch+":"+path
        r = subprocess.run(["/git/git","show",arg],cwd=root,capture_output=True)
        result = run(arg)
        assert r.returncode==code and result==(code,r.stdout)
        print("MATCH",label,arg,len(r.stdout),"bytes exit",code)
        return r.stdout
    site = "site/build.mjs"
    (root/"site").mkdir()
    (root/site).write_bytes(b"local draft\n")
    tip_body = compare("main",site,"tip")
    old_body = compare("verified-git",site,"parent")
    assert tip_body!=old_body and tip_body!=b"local draft\n"
    added = "blob/recursivetree/main.rs"
    compare("main",added,"added")
    compare("verified-git",added,"absent",128)
    compare("missing",site,"unknown",128)
    binary = compare("main","blob/evidence/tree-codec/demo.mp4","binary")
    assert len(binary)==1512975 and b"\0" in binary
    git("update-ref","refs/heads/main",parent.strip(),tip)
    assert compare("main",site,"moved")==old_body
    git("update-ref","refs/heads/main",tip,parent.strip())
    assert compare("main",site,"restored")==tip_body
    path = site.encode()
    branch = b"refs/heads/main"
    arg = branch+b":"+path
    request = new.encode()+b":"+path
    fields = [arg,branch,path,new.encode()+b"\n"]
    assert subprocess.check_output([here/"candidate"],input=cli.packet(fields,request))==request
    for i,value in [(0,branch+b"/"+path),(0,arg+b"x"),(1,b"refs/heads/verified-git"),
                    (2,path+b"x"),(3,old.encode()+b"\n")]:
        bad = fields.copy()
        bad[i] = value
        r = subprocess.run([here/"candidate"],input=cli.packet(bad,request),capture_output=True)
        assert (r.returncode,r.stdout)==(2,b"")
    for bad in (b"refs/heads/main",b"refs/heads/main:",branch+b":../site",branch+b":site",b"main:"+path):
        assert run(bad)==(128,b"")
    print("PASS wrong delimiter, branch, root, path and directory refused")
    assert metadata()==before and git("show-ref")==refs
    assert (common/"HEAD").read_bytes()==primary and (common/"index").read_bytes()==initial
    assert not (admin/"index").exists() and (root/site).read_bytes()==b"local draft\n"
    print("PASS local draft, primary index and sibling metadata preserved")
