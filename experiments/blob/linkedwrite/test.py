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
    marker = attached/".git"
    fields = [marker.read_bytes(),(admin/"gitdir").read_bytes(),os.fsencode(admin),os.fsencode(marker),
              (admin/"commondir").read_bytes(),os.fsencode(base),os.fsencode(base/"worktrees")+b"/",
              b"review",os.fsencode(base/"objects")]
    for i in (5,6,7,8):
        wrong = fields.copy()
        wrong[i] += b"x"
        data = b"".join(len(x).to_bytes(2,"big")+x for x in wrong[:-1])+wrong[-1]
        assert subprocess.run([here/"candidate"],input=data).returncode==2
    print("PASS wrong shared base, prefix, checkout name and object store refused")

    def run(code):
        r = subprocess.run([sys.executable,"-B",here/"cli.py","write-tree"],cwd=attached,
                           capture_output=True,env=isolated,timeout=900)
        assert r.returncode==code,r.stderr
        if code:
            assert not r.stdout
        return r.stdout

    oid = git("-C",attached,"rev-parse",":"+decoder).strip().decode()
    loose = base/"objects"/oid[:2]/oid[2:]
    loose.rename(loose.with_suffix(".saved"))
    run(128)
    loose.with_suffix(".saved").rename(loose)
    print("PASS missing staged object refused before writing trees")
    alt = Path(tmp)/"alternate"
    alt.write_bytes(before)
    result = run(0)
    tree = result.strip().decode()
    assert tree!=new and git("show",tree+":"+decoder)==staged
    listing = git("ls-tree","-r","-z",tree)
    assert listing.count(b"\0")==2349
    print("READBACK",tree,len(staged),"decoder bytes before Git write-tree")
    oracle = subprocess.run(["/git/git","write-tree"],cwd=attached,check=True,capture_output=True,
                            env=dict(os.environ,GIT_INDEX_FILE=str(alt))).stdout
    assert result==oracle
    assert git("diff-tree","-r","-z","--name-status",new,tree)==b"M\0"+decoder.encode()+b"\0"
    assert git("ls-tree","-r","-z",oracle.strip())==listing
    print("MATCH Git write-tree",tree,"2349 paths")
    assert source.read_bytes()==working and index.read_bytes()==before
    assert preserved==[p.read_bytes() for p in siblings] and (base/"HEAD").read_bytes()==primary
    print("PASS only decoder changed, all three indexes and working edit preserved")
