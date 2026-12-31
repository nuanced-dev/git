"""Check snapshots against Git's raw tree bodies in a disposable repository."""
from ancestorinstall.files import install
import files as host
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import shutil
from checkoutall.export import export

here = Path.cwd()
checker = here/"candidate"
for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]
os.environ.update(GIT_EXEC_PATH="/git",GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL="/dev/null")


def run(*args,data=b"",status=0):
    p = subprocess.run(args,input=data,capture_output=True,timeout=30)
    assert p.returncode == status, (args,p.returncode,p.stderr[:160])
    return p.stdout


def git(*args,**kw):
    return run("/git/git",*args,**kw)


for role in ("AUTHOR","COMMITTER"):
    for key,value in (("NAME","Test"),("EMAIL","test@example.org"),("DATE","1117148400 +0000")):
        os.environ[f"GIT_{role}_{key}"] = value


def commit(tree,*parents):
    args = [x for p in parents for x in ("-p",p)]
    return git("commit-tree",tree,*args,data=b"snapshot\n").strip()


def attach(oid):
    git("update-ref","refs/heads/main",oid)
    git("symbolic-ref","HEAD","refs/heads/main")
    assert git("rev-parse","HEAD").strip()==oid


def check(depth,baseline,status=0):
    before = index.read_bytes(),host.manifest("out")
    try:
        host.verify(".git",b"main",tip,depth,baseline)
    except subprocess.CalledProcessError as exc:
        assert status == exc.returncode == 2
    else:
        assert status == 0
    assert before == (index.read_bytes(),host.manifest("out"))
    assert not Path(".git/index.lock").exists()


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    git("init","-q","--template=","--object-format=sha1")
    index = Path(".git/index")
    versions = []
    for i in range(3):
        files = [(b"README",b"package"),(b"src/raw\n\xff",bytes([0,255,i]))]
        for path,body in files:
            p = Path(os.fsdecode(path))
            p.parent.mkdir(exist_ok=True)
            p.write_bytes(body)
        git("add","--all")
        tree = git("write-tree").strip()
        parents = [v[0] for v in versions[::-1]]
        versions.append((commit(tree,*parents),files))
    tip = versions[-1][0]
    attach(tip)
    index.unlink()
    saved = []
    for depth,(oid,baseline) in enumerate(versions[::-1]):
        rev = f"HEAD~{depth}"
        assert git("rev-parse",rev).strip()==oid
        install(".git",tip,depth)
        export()
        check(depth,baseline)
        with tempfile.TemporaryDirectory() as d:
            env = dict(os.environ,GIT_INDEX_FILE=str(Path(d)/"index"))
            subprocess.run(["/git/git","read-tree",rev],env=env,check=True)
            expected = subprocess.check_output(["/git/git","ls-files","--stage","-z"],env=env)
            assert git("ls-files","--stage","-z")==expected
            oracle = Path(d)/"oracle"
            subprocess.run(["/git/git","checkout-index","--prefix="+str(oracle)+"/","--all"],
                           env=env,check=True)
            assert host.manifest(oracle)==host.manifest("out")==[(b"out/"+p,b) for p,b in baseline]
            env["GIT_INDEX_FILE"] = str(Path(d)/"fresh")
            subprocess.run(["/git/git","update-index","-z","--index-info"],
                           input=git("ls-tree","-rz",rev),env=env,check=True)
            assert Path(env["GIT_INDEX_FILE"]).read_bytes()==index.read_bytes()
        saved.append(index.read_bytes())
        index.unlink()
        shutil.rmtree("out")
        print(f"PASS {rev} matches Git stage listing, index bytes and exported files")
    baseline = versions[1][1]
    index.write_bytes(saved[1])
    export()
    check(1,baseline)
    path = Path("out")/os.fsdecode(baseline[-1][0])
    for i in (0,2):
        other = versions[2-i][1]
        check(1,other,2)
        check(i,baseline,2)
        index.write_bytes(saved[i])
        check(1,baseline,2)
        index.write_bytes(saved[1])
        path.write_bytes(other[-1][1])
        check(1,baseline,2)
        index.write_bytes(saved[i])
        check(1,other,2)
        check(i,other)
        index.write_bytes(saved[1])
        path.write_bytes(baseline[-1][1])
    print("PASS ten swaps refused, including coordinated index, export and manifest changes")
    git("update-ref","refs/heads/other",tip)
    git("symbolic-ref","HEAD","refs/heads/other")
    check(1,baseline,2)
    attach(tip)
    git("update-ref","--no-deref","HEAD",tip)
    check(1,baseline,2)
    attach(commit(git("rev-parse",b"HEAD^{tree}").strip(),tip))
    check(1,baseline,2)
    attach(tip)
    check(1,baseline)
    print("PASS wrong branch at same ID, detached HEAD and stale tip refused")
    path.unlink()
    check(1,baseline,2)
    path.write_bytes(baseline[-1][1])
    git("write-tree")
    assert index.read_bytes()!=saved[1]
    check(1,baseline,2)
    print("PASS missing export and Git cache-tree extension refused")
