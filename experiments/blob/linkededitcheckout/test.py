import os
import shutil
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

    site,rust = "site/build.mjs","blob/recursivetree/main.rs"
    paths = (site,rust)
    git("read-tree","HEAD")
    for checkout in (attached,detached):
        git("-C",checkout,"read-tree","HEAD")
    git("-C",attached,"checkout-index","-u","--",*paths)
    admin = repo/".git/worktrees/review"
    index,lock = admin/"index",admin/"index.lock"
    siblings = [repo/".git/index",repo/".git/worktrees/prior/index"]
    preserved = [p.read_bytes() for p in siblings]
    files = [attached/name for name in paths]
    original = [file.read_bytes() for file in files]
    edited = [data+b"\n// paired edit\n" for data in original]
    for file,data in zip(files,edited):
        file.write_bytes(data)
    subprocess.run([sys.executable,"-B",here.parent/"linkedpairadd/cli.py",
                    "--literal-pathspecs","add","--",*paths],cwd=attached,env=isolated,check=True)
    drafts = [data+b"// later draft\n" for data in edited]
    for file,data in zip(files,drafts):
        file.write_bytes(data)
    before = index.read_bytes()
    refs = git("show-ref")
    listing = git("-C",attached,"ls-files","-sz")
    rows = {r[50:]:r+b"\0" for r in listing.split(b"\0")[:-1]}
    assert len(rows)==2349
    alt = Path(tmp)/"index-copy"
    alt.write_bytes(before)
    objects = Path(tmp)/"oracle-objects"
    shutil.copytree(repo/".git/objects",objects)
    def oracle(*args):
        return subprocess.check_output(["/git/git",*args],cwd=attached,
                    env=dict(os.environ,GIT_INDEX_FILE=str(alt),GIT_OBJECT_DIRECTORY=str(objects)))
    p,q = rust.encode(),site.encode()
    def status(label,xy):
        args = ["--literal-pathspecs","status","--porcelain=v1","-z","--untracked-files=no","--",*paths]
        expected = b"".join(xy+b" "+name+b"\0" for name in (p,q)) if xy else b""
        actual = subprocess.check_output([sys.executable,"-B",here.parent/"linkedpairstatus/cli.py",*args],
                                        cwd=attached,env=isolated)
        assert actual==oracle(*args)==expected
        print("STATUS",label,repr(actual))
    status("before",b"MM")
    branch = b"verified-git"
    msg = b"Update the site and recursive tree reader"
    sym = (admin/"HEAD").read_bytes()
    def run(cwd,name,parent,code):
        r = subprocess.run([sys.executable,"-B",here.parent/"linkededitadvance/cli.py",name,parent,"-m",msg],
                           cwd=cwd,env=isolated,capture_output=True,timeout=1200)
        assert r.returncode==code,r.stderr
        if code:
            assert not r.stdout
        return r.stdout
    previous = git("rev-parse","HEAD~1").strip()
    run(attached,branch,previous,2)
    run(attached,b"main",tip,2)
    run(detached,branch,previous,2)
    print("PASS stale parent, wrong branch and detached HEAD refused")
    ref = repo/".git/refs/heads/verified-git"
    held = ref.with_suffix(".lock")
    held.write_bytes(b"held")
    run(attached,branch,tip,2)
    assert held.read_bytes()==b"held"
    held.unlink()
    assert git("show-ref")==refs and index.read_bytes()==before
    print("PASS held lock preserved and refs unchanged on refusal")
    print("START attached advance on",len(rows),"entries with two later drafts")
    result = run(attached,branch,tip,0)
    child = result.strip()
    body = git("cat-file","commit",child)
    line = git("rev-parse",child+b"^{tree}")
    tree = line.strip().decode()
    assert body.startswith(b"tree "+line+b"parent "+tip+b"\n")
    assert git("rev-list","--parents","-1",child)==child+b" "+tip+b"\n"
    assert tree not in (old,new)
    content = [git("show",child+b":"+name.encode()) for name in paths]
    assert content==edited
    print("READBACK",len(content[0]),"site bytes and",len(content[1]),"Rust bytes")
    actual = git("ls-tree","-r","-z",tree)
    assert actual.count(b"\0")==len(rows)
    expected = b"M\0"+p+b"\0M\0"+q+b"\0"
    assert git("diff-tree","-r","-z","--no-renames","--name-status",tip,child)==expected
    git("fsck","--strict","--no-dangling",child)
    assert line==oracle("write-tree") and actual==oracle("ls-tree","-r","-z",tree)
    print("MATCH Git write-tree",tree,len(rows),"paths")
    print("PASS strict fsck and exactly two modifications")
    assert result==oracle("commit-tree",tree,"-p",tip,"-m",msg)
    assert body==oracle("cat-file","commit",child)
    print("PARENT",tip.decode())
    print("CHILD",child.decode())
    print("MATCH Git commit-tree",len(body),"commit bytes and identical ID")
    assert git("-C",attached,"rev-parse","HEAD")==result
    assert not any(p.exists() for p in (held,repo/".git/logs",admin/"logs"))
    check = Path(tmp)/"oracle.git"
    git("init","--bare","-q","--template=","--object-format=sha1",check)
    def reference(*args):
        return subprocess.run(["/git/git","--git-dir",check,*args],check=True,capture_output=True,
                              env=dict(os.environ,GIT_OBJECT_DIRECTORY=str(objects))).stdout
    reference("update-ref","refs/heads/verified-git",tip)
    reference("update-ref","refs/heads/verified-git",child,tip)
    assert (check/"refs/heads/verified-git").read_bytes()==ref.read_bytes()==result
    print("MATCH Git update-ref in separate repository and linked HEAD readback")
    head = sym
    flags = bytes([len(head),len(branch),2])+len(body).to_bytes(2,"big")
    packet = bytes([len(head)])+head+tree.encode()+tip+b"\n"+flags+tip+tip+b"\n"+result+tree.encode()+b"\n"+head+branch+body+body
    assert subprocess.check_output([here.parent/"linkededitadvance/candidate"],input=packet)==result
    for pos in (1,1+len(head),41+len(head),-1):
        bad = bytearray(packet)
        bad[pos] ^= 1
        r = subprocess.run([here.parent/"linkededitadvance/candidate"],input=bad,capture_output=True)
        assert r.returncode==2 and not r.stdout
    print("PASS changed HEAD, wrong root, mismatched linked revision and altered stored child refused")
    assert (admin/"HEAD").read_bytes()==sym
    status("after",b" M")
    assert [f.read_bytes() for f in files]==drafts
    assert git("show-ref")==refs.replace(tip+b" refs/heads/verified-git",child+b" refs/heads/verified-git") and (repo/".git/HEAD").read_bytes()==primary
    assert index.read_bytes()==before and not lock.exists()
    assert preserved==[f.read_bytes() for f in siblings]
    print("PASS both drafts, main and three indexes preserved")

    def setup(tool,*args):
        subprocess.run([sys.executable,"-B",here.parent/tool/"cli.py",*args],
                       cwd=repo,env=isolated,check=True)
    base = Path(tmp)
    common = repo/".git"
    review = "refs/heads/verified-git"
    setup("linkedcreate","worktree","add","--detach","--no-checkout","replica",child)
    replica = base/"replica"
    def fresh(tool,*args,data=b""):
        return subprocess.check_output([sys.executable,"-B",here.parent/tool/"cli.py",*args],
                                       cwd=replica,env=isolated,input=data)
    fresh("linkedrefread","read-tree",review)
    fresh_index = common/"worktrees/replica/index"
    frozen = fresh_index.read_bytes()
    fresh_rows = fresh("linkedstage","ls-files","-sz")
    assert fresh_rows==listing==git("-C",replica,"ls-files","-sz")
    other = {r[50:]:r+b"\0" for r in fresh_rows.split(b"\0")[:-1]}
    requests = fresh("linkedfiles","--literal-pathspecs","ls-files","-z","--",p,q)
    assert requests==p+b"\0"+q+b"\0"
    fresh("linkedpopulate","checkout-index","-z","--stdin",data=requests)
    copies = [(replica/name).read_bytes() for name in paths]
    assert copies==content==edited
    assert git("-C",replica,"rev-parse","HEAD")==result
    assert (common/"worktrees/replica/HEAD").read_bytes()==result
    print("MATCH detached sibling",len(other),"stage rows and",sum(map(len,copies)),"bytes across two files")
    def record(k,name):
        return [name,rows[name][7:47],rows[name],other[name],edited[k],content[k],copies[k],(attached/os.fsdecode(name)).read_bytes()]
    def verify(fields,code):
        packet = b"".join(len(v).to_bytes(4,"big")+v for v in fields)
        r = subprocess.run([here/"candidate"],input=packet,capture_output=True)
        assert (r.returncode,r.stdout)==(code,b"")
    left,right = record(1,p),record(0,q)
    revisions = [child,ref.read_bytes(),(common/"worktrees/replica/HEAD").read_bytes()]
    verify(revisions+left+right,0)
    for i in range(3):
        changed = revisions.copy()
        changed[i] = tip if i==0 else tip+b"\n"
        verify(changed+left+right,2)
    print("PASS wrong child, moved branch and wrong detached HEAD refused")
    verify(revisions+left+left,2)
    for pos in (3,6,11,14,15):
        bad = left+right
        bad[pos] = bad[14] if pos==15 else bad[pos]+b"!"
        verify(revisions+bad,2)
    print("PASS duplicate path, altered rows, changed copies and draft substitution refused")
    args = ["--literal-pathspecs","status","--porcelain=v1","-z","--untracked-files=no","--",*paths]
    assert fresh("linkedpairstatus",*args)==git("-C",replica,*args)==b""
    print("MATCH Git status clean for both recovered paths")
    status("original",b" M")
    assert [f.read_bytes() for f in files]==drafts
    assert fresh_index.read_bytes()==frozen and index.read_bytes()==before
    assert preserved==[f.read_bytes() for f in siblings]
    print("PASS both drafts and four indexes preserved through checkout")
