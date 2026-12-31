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
    repo = Path(tmp)/"repo"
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
    attached = Path(tmp)/"review"
    detached = Path(tmp)/"prior"
    git("worktree","add","--no-checkout","-b","verified-git",attached,"HEAD")
    git("worktree","add","--no-checkout","--detach",detached,"HEAD~1")
    print("SOURCE two Git worktrees at adjacent public experiments snapshots")

    decoder = "blob/trees/src/lib.rt"
    git("read-tree","HEAD")
    for checkout in (attached,detached):
        git("-C",checkout,"read-tree","HEAD")
        git("-C",checkout,"checkout-index","-u","--",decoder)
    admin = repo/".git/worktrees/review"
    index = admin/"index"
    lock = admin/"index.lock"
    siblings = [repo/".git/index",repo/".git/worktrees/prior/index"]
    preserved = [p.read_bytes() for p in siblings]
    source = attached/decoder
    original = source.read_bytes()
    staged = original+b"\n// linked edit\n"
    working = staged+b"// working\n"
    source.write_bytes(staged)
    subprocess.run([sys.executable,"-B",here.parent/"linkedadd/cli.py","--literal-pathspecs","add","--",decoder],
                   cwd=attached,check=True,env=isolated)
    source.write_bytes(working)
    before = index.read_bytes()
    assert git("-C",attached,"show",":"+decoder)==staged
    print("SOURCE decoder HEAD, staged and working bytes",len(original),len(staged),len(working))
    base = repo/".git"
    import shutil
    refs = git("show-ref")
    heads = [admin/"HEAD",base/"worktrees/prior/HEAD",base/"HEAD"]
    saved = [p.read_bytes() for p in heads]
    msg = b"Stage the linked decoder"
    line = new.encode()+b"\n"
    other = git("rev-parse","HEAD~1").strip()
    branch = b"verified-git"
    ref = base/"refs/heads/verified-git"
    lock = ref.with_suffix(".lock")
    def run(parent,code,checkout=attached,name=branch):
        r = subprocess.run([sys.executable,"-B",here/"cli.py",name,parent,"-m",msg],cwd=checkout,
                           capture_output=True,env=isolated,timeout=900)
        assert r.returncode==code,r.stderr
        if code:
            assert not r.stdout
        return r.stdout

    run(other,2)
    run(tip,2,name=b"main")
    run(other,2,checkout=detached)
    lock.write_bytes(b"held")
    run(tip,2)
    assert lock.read_bytes()==b"held" and refs==git("show-ref")
    lock.unlink()
    print("PASS stale parent, wrong branch, detached HEAD and held lock refused")
    assert not (base/"logs").exists() and not (admin/"logs").exists()
    alt = Path(tmp)/"alternate"
    alt.write_bytes(before)
    objects = Path(tmp)/"oracle-objects"
    shutil.copytree(base/"objects",objects)
    def oracle(*args):
        env = dict(os.environ,GIT_INDEX_FILE=str(alt),GIT_OBJECT_DIRECTORY=str(objects))
        return subprocess.run(["/git/git",*args],cwd=attached,env=env,check=True,capture_output=True).stdout

    output = run(tip,0)
    child = output.strip()
    body = git("cat-file","commit",child)
    tree = git("rev-parse",child+b"^{tree}").strip()
    assert tree.decode()!=new and git("show",child+b":"+decoder.encode())==staged
    assert body.startswith(b"tree "+tree+b"\nparent "+tip+b"\n")
    assert git("ls-tree","-r","-z",tree).count(b"\0")==2349
    print("READBACK",tree.decode(),len(staged),"decoder bytes before Git commit-tree")
    assert oracle("write-tree")==tree+b"\n"
    assert oracle("commit-tree",tree,"-p",tip,"-m",msg)==output
    assert oracle("cat-file","commit",child)==body
    assert git("diff-tree","-r","-z","--name-status",tip,child)==b"M\0"+decoder.encode()+b"\0"
    git("fsck","--strict","--no-dangling",child)
    print("PARENT",tip.decode())
    print("CHILD",child.decode())
    print("MATCH",len(body),"commit bytes, 2349 paths and one decoder edit")
    assert source.read_bytes()==working and index.read_bytes()==before
    assert preserved==[p.read_bytes() for p in siblings]
    assert saved==[p.read_bytes() for p in heads] and not lock.exists()
    assert git("show-ref")==refs.replace(tip+b" refs/heads/verified-git",child+b" refs/heads/verified-git")
    assert git("-C",attached,"show","HEAD:"+decoder)==staged
    assert git("-C",detached,"rev-parse","HEAD").strip()==other
    assert git("rev-parse","HEAD").strip()==tip
    print("PASS strict fsck, main, detached HEAD, three indexes and working edit preserved")
    check = Path(tmp)/"oracle.git"
    git("init","--bare","-q","--template=","--object-format=sha1",check)
    def reference(*args):
        return subprocess.run(["/git/git","--git-dir",check,*args],check=True,capture_output=True,
                              env=dict(os.environ,GIT_OBJECT_DIRECTORY=str(objects))).stdout
    reference("update-ref","refs/heads/verified-git",tip)
    reference("update-ref","refs/heads/verified-git",child,tip)
    assert (check/"refs/heads/verified-git").read_bytes()==ref.read_bytes()==output
    print("MATCH Git update-ref in separate repository and linked HEAD readback")
    head = saved[0]
    flags = bytes([len(head),len(branch),2])+len(body).to_bytes(2,"big")
    packet = tip+b"\n"+flags+tip+tip+b"\n"+output+tree+b"\n"+head+branch+body+body
    assert subprocess.check_output([here/"candidate"],input=packet)==output
    for pos in (0,-1):
        bad = bytearray(packet)
        bad[pos] ^= 1
        r = subprocess.run([here/"candidate"],input=bad,capture_output=True)
        assert r.returncode==2 and not r.stdout
    print("PASS mismatched linked revision and altered stored child refused")
