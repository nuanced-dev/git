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




flags = ["--literal-pathspecs","status","--porcelain=v1","-z","--untracked-files=no","--no-renames","--"]
os.environ["GIT_OPTIONAL_LOCKS"] = "0"

def run(root,paths,status=0):
    r = subprocess.run([sys.executable,"-B",here.parent/"linkedaddedstatus/cli.py",*flags,*paths],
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

    import cli
    query = "blob/trees/"
    a,b,c = "blob/trees/main.rs","blob/trees/read.rs","blob/trees/src/lib.rt"
    outside = "blob/recursivetree/main.rs"
    indexes = [repo/".git/worktrees"/r.name/"index" for r in (attached,detached)]
    for checkout in (attached,detached):
        git("-C",checkout,"read-tree","HEAD")
    paths = git("-C",attached,"ls-files","-z","--",query).split(b"\0")[:-1]
    assert len(paths)==14
    git("-C",attached,"checkout-index","--",*paths,outside)
    prior = indexes[1].read_bytes()
    print("SELECT",len(paths),"tracked files under",query)
    def compare(label,states):
        before = [p.read_bytes() for p in indexes]
        expected = b"".join(xy+b" "+name.encode()+b"\0" for name,xy in sorted(states.items()))
        result = run(attached,[query])
        assert result==git("-C",attached,*flags,query)==expected,(result,expected)
        assert before==[p.read_bytes() for p in indexes]
        print("MATCH",label,repr(expected))

    extra = query+"src/new.rt"
    newfile = attached/extra
    index = indexes[0]
    lock = index.with_suffix(".lock")
    before = index.read_bytes()
    def insert(path,code):
        r = subprocess.run([sys.executable,"-B",here.parent/"linkedinsert/cli.py","--literal-pathspecs","add","--",path],
                           cwd=attached,env=isolated,capture_output=True,timeout=240)
        assert (r.returncode,r.stdout)==(code,b""),r.stderr

    insert(extra,128)
    newfile.symlink_to(attached/a)
    insert(extra,128)
    newfile.unlink()
    body = b"staged\x00body\n"
    newfile.write_bytes(body)
    lock.write_bytes(b"held")
    insert(extra,128)
    assert lock.read_bytes()==b"held"
    lock.unlink()
    insert(a,128)
    assert index.read_bytes()==before and not lock.exists()
    print("PASS missing file, symlink, held lock and occupied entry refused")
    alt = Path(tmp)/"alt"
    alt.write_bytes(before)
    def oracle(*args):
        return subprocess.check_output(["/git/git",*args],cwd=attached,env=dict(os.environ,GIT_INDEX_FILE=str(alt)))
    baseline = git("-C",attached,"ls-files","-sz")
    def check(label,names,code=0):
        flags = ["--literal-pathspecs","ls-files","--others","-z","--",query]
        saved = [i.read_bytes() for i in indexes]
        r = subprocess.run([sys.executable,"-B",here/"cli.py",*flags],cwd=attached,env=isolated,capture_output=True,timeout=240)
        expected = b"".join(p.encode()+b"\0" for p in sorted(names))
        assert (r.returncode,r.stdout)==(code,expected),(r.stderr,r.stdout)
        assert saved==[i.read_bytes() for i in indexes]
        if not code:
            assert expected==git("-C",attached,*flags)
            print("MATCH",label,repr(expected))

    (attached/"outside.rt").write_bytes(b"outside")
    check("before",[extra])
    insert(extra,0)
    check("staged",[])
    assert git("-C",attached,"show",":"+extra)==body==newfile.read_bytes()
    saved = index.read_bytes()
    insert(extra,128)
    oracle("--literal-pathspecs","add","--",extra)
    listing = git("-C",attached,"ls-files","-sz")
    assert listing==oracle("ls-files","-sz") and listing.count(b"\0")==2350
    print("MATCH 2350 stage records and 12 binary bytes")
    draft = b"later draft\x00\n"
    newfile.write_bytes(draft)
    compare("edited",{extra:b"AM"})
    args = ["--literal-pathspecs","restore","--staged","--"]
    def restore(path,code):
        r = subprocess.run([sys.executable,"-B",here.parent/"linkedunstage/cli.py",*args,path],
                           cwd=attached,env=isolated,capture_output=True,timeout=240)
        assert (r.returncode,r.stdout)==(code,b""),r.stderr

    lock.write_bytes(b"busy")
    restore(extra,128)
    assert lock.read_bytes()==b"busy"
    lock.unlink()
    restore(a,128)
    assert index.read_bytes()==saved and not lock.exists()
    print("PASS held lock and path present in HEAD refused")
    restore(extra,0)
    oracle(*args,extra)
    assert baseline==git("-C",attached,"ls-files","-sz")==oracle("ls-files","-sz")
    assert baseline.count(b"\0")==2349
    print("MATCH 2349 original stage records after restore")
    final = index.read_bytes()
    restore(extra,128)
    compare("tracked",{})
    assert git("-C",attached,"ls-files","--others","-z","--",extra)==extra.encode()+b"\0"
    assert newfile.read_bytes()==draft and not lock.exists()
    assert [f.read_bytes() for f in indexes]==[final,prior] and (repo/".git/HEAD").read_bytes()==primary
    print("PASS untracked draft, sibling index and primary HEAD preserved")

    check("restored",[extra])
    more = [query+"draft file",query+"src/also.rt"]
    for name in more:
        (attached/name).write_bytes(b"extra")
    check("multiple",more+[extra])
    (attached/query/"alias").symlink_to(attached/a)
    check("symlink",[],128)
    print("PASS four Git untracked listings and symlink refusal")
