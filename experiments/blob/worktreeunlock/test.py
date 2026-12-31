import shutil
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
    base = Path(tmp)/"candidate space"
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
    parent = git("rev-parse","HEAD~1").strip()
    for branch,oid in [("verified-git",tip),("previous",parent),("spare",tip)]:
        git("update-ref","refs/heads/"+branch,oid)
    refs = git("show-ref")
    flags = ["worktree","list","--porcelain","-z"]
    registry = repo/".git/worktrees"

    def run(code=0):
        r = subprocess.run([sys.executable,"-B",here.parent/"worktreelock/cli.py",*flags],
                           cwd=repo,env=isolated,capture_output=True)
        assert r.returncode==code,r.stderr
        if code:
            assert not r.stdout
        return r.stdout

    def compare(label,count):
        actual = run()
        assert actual==git(*flags) and actual.count(b"\0\0")==count
        assert actual.endswith(b"\0\0")
        print("MATCH",label,count,"records",len(actual),"bytes")
        return actual

    def create(package,*args):
        subprocess.run([sys.executable,"-B",here.parent/package/"cli.py","worktree","add",*args],
                       cwd=repo,env=isolated,check=True)

    compare("primary",1)
    create("linkedattach","--no-checkout","review","verified-git")
    compare("attached",2)
    create("linkedcreate","--detach","--no-checkout","prior",parent)
    result = compare("mixed",3)
    assert result.index(b"/repo\0")<result.index(b"/prior\0")<result.index(b"/review\0")
    assert b"HEAD "+parent+b"\0detached\0\0" in result
    assert b"HEAD "+tip+b"\0branch refs/heads/verified-git\0\0" in result
    print("PASS primary first, then prior detached and review attached")
    git("update-ref","refs/heads/verified-git",parent,tip)
    changed = compare("moved",3)
    assert changed!=result
    git("update-ref","refs/heads/verified-git",tip,parent)
    admin = registry/"review"
    def snapshot():
        return {f:f.read_bytes() for d in (registry,base/"prior",base/"review")
                for f in d.rglob("*") if f.is_file()}
    saved = snapshot()
    def lock(name,reason=None,code=0):
        args = ["worktree","lock"]
        if reason is not None:
            args.extend(["--reason",reason])
        args.append(name)
        r = subprocess.run([sys.executable,"-B",here.parent/"worktreelock/cli.py",*args],cwd=repo,env=isolated,capture_output=True)
        assert (r.returncode,r.stdout)==(code,b""),r.stderr
        return args

    def unlock(name,code=0):
        r = subprocess.run([sys.executable,"-B",here/"cli.py","worktree","unlock",name],
                           cwd=repo,env=isolated,capture_output=True)
        assert (r.returncode,r.stdout)==(code,b""),r.stderr

    for name in ("repo","missing","../review","review"):
        unlock(name,128)
    target = admin/"locked"
    target.symlink_to(repo/".git/HEAD")
    unlock("review",128)
    assert target.is_symlink()
    target.unlink()
    for bad in (b"bad",b"\n",b" hold\n",b"x"*256+b"\n"):
        target.write_bytes(bad)
        unlock("review",128)
        assert target.read_bytes()==bad
    target.unlink()
    print("PASS primary, missing, unsafe, unlocked, symlink and malformed targets refused")
    lock("review","hold for review")
    git("worktree","lock",base/"prior")
    both = compare("both",3)
    other = registry/"prior/locked"
    identity = other.stat()
    body = target.read_bytes()
    link = base/"review/.git"
    fields = [*cli.records(admin,link),body[:-1],body]
    def check(parts,current,code):
        r = subprocess.run([here/"candidate"],input=cli.packet(parts,current),capture_output=True)
        assert (r.returncode,r.stdout)==(code,b"")
    check(fields,body,0)
    check(fields,b"changed\n",2)
    for i,value in [(5,os.fsencode(other)),(1,b"wrong\n"),(6,b"wrong"),(4,b"..\n")]:
        bad = fields.copy()
        bad[i] = value
        check(bad,body,2)
    print("PASS crossed destination, backlink, reason, common directory and changed bytes refused")
    dfd = os.open(admin,os.O_RDONLY|os.O_DIRECTORY)
    try:
        with target.open("rb") as stream:
            replacement = admin/"replacement"
            replacement.write_bytes(body)
            replacement.replace(target)
            try:
                cli.remove(admin,dfd,stream,body)
            except ValueError:
                pass
            else:
                raise AssertionError("replaced lock accepted")
    finally:
        os.close(dfd)
    assert target.read_bytes()==body
    print("PASS same bytes on a replacement inode refused")
    unlock("review")
    assert not target.exists() and os.path.samestat(identity,other.stat()) and other.read_bytes()==b""
    one = compare("detached-only",3)
    assert one==both.replace(b"locked hold for review\0",b"")
    unlock("review",128)
    print("PASS attached lock removed and detached lock preserved")
    unlock("prior")
    assert not other.exists() and compare("unlocked",3)==result
    print("PASS detached lock removed and original listing restored")
    git("worktree","lock","--reason","hold for review",base/"review")
    git("worktree","lock",base/"prior")
    assert git(*flags)==both
    git("worktree","unlock",base/"review")
    assert git(*flags)==one
    git("worktree","unlock",base/"prior")
    assert git(*flags)==result
    print("MATCH independent Git unlock sequence")
    assert saved==snapshot() and git("show-ref")==refs
    assert (repo/".git/HEAD").read_bytes()==primary and (repo/".git/index").read_bytes()==initial
    print("PASS primary HEAD, refs, index and sibling metadata preserved")
