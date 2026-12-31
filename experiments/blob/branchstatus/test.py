import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zlib
import hashlib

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


import cli
from statrestore.cli import records


def run(tool,*args,status=0):
    r = subprocess.run([sys.executable,"-B",here.parent/tool/"cli.py",*args],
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
    git("update-ref","refs/heads/main",tip)
    index = repo/".git/index"
    git("read-tree","HEAD")
    initial = index.read_bytes()
    reference = repo/".git/oracle"
    reference.write_bytes(initial)
    script = b"site/README.md"
    paths = git("ls-files","-z","--","blob/trees").split(b"\0")[:-1]
    assert len(paths)==14 and script not in paths
    git("checkout-index","-u","--",script,*paths)
    assert git("write-tree").strip()==new.encode()
    initial = index.read_bytes()
    reference.write_bytes(initial)
    initial_records,cache = records(initial,git("ls-files","-z").split(b"\0")[:-1])
    assert cache.startswith(b"TREE") and all(any(initial_records[p][:24]) for p in paths+[script])
    print("SOURCE Git v2 index with TREE cache and 15 populated stat records")
    prefix = b"blob/trees"
    decoder = prefix+b"/src/lib.rt"
    removed = prefix+b"/play.py"
    fresh = prefix+b"/src/new.rt"
    unusual = prefix+b"/notes\tline\n.txt"
    def local(p):
        return repo/os.fsdecode(p)
    def check(query,expected,branch=b"main"):
        expected = b"## "+branch+b"\0"+expected
        args = ["--literal-pathspecs","status","--porcelain=v1","-z","--branch","--no-renames","--",query]
        before = index.read_bytes()
        actual = run("branchstatus",*args)
        assert actual==git("--no-optional-locks",*args)==expected,(actual,expected)
        assert index.read_bytes()==before and git("rev-parse","HEAD").strip()==tip
        print("MATCH",actual.count(b"\0"),"rows",len(actual),"bytes",repr(actual))
    head,line,name = cli.snapshot(repo/".git")
    for bad in [(head,line,b"other",tip),(head,line,name,b"1"*40),
                (line,line,name,tip),(head,line[:-1]+b"!",name,tip)]:
        try:
            cli.header(*bad)
        except subprocess.CalledProcessError as error:
            assert error.returncode==2 and not error.output
        else:
            raise AssertionError("invalid branch accepted")
    print("PASS wrong branch, stale ID, detached HEAD and malformed ref refused")
    sentinel = local(prefix+b"/linked")
    sentinel.symlink_to(local(script))
    run("branchstatus","--literal-pathspecs","status","--porcelain=v1","-z","--branch","--no-renames","--",prefix,status=128)
    assert index.read_bytes()==initial
    sentinel.unlink()
    print("PASS symlink refused without partial output")
    local(script).write_bytes(b"outside edit\n")
    local(prefix+b"uffix").mkdir()
    local(prefix+b"uffix/out").write_bytes(b"outside\n")
    check(prefix,b"")
    print("PASS outside edit and untracked sibling excluded")
    original = local(removed).read_bytes()
    local(removed).unlink()
    local(decoder).write_bytes(local(decoder).read_bytes()+b"\n// edit\n")
    local(fresh).write_bytes(b"// new file\n")
    local(unusual).write_bytes(b"notes\n")
    folder = prefix+b"/drafts/"
    first,second = folder+b"a.rt",folder+b"deep/b.rt"
    local(second).parent.mkdir(parents=True)
    local(first).write_bytes(b"first")
    local(second).write_bytes(b"second")
    check(prefix,b" D "+removed+b"\0 M "+decoder+b"\0?? "+folder+b"\0?? "+unusual+b"\0?? "+fresh+b"\0")
    print("PASS two nested files grouped under ?? blob/trees/drafts/")
    assert run("statall","--literal-pathspecs","add","-A","--",prefix)==b""
    rows = b"A  "+first+b"\0A  "+second+b"\0A  "+unusual+b"\0D  "+removed+b"\0M  "+decoder+b"\0A  "+fresh+b"\0"
    check(prefix+b"/",rows)
    print("PASS M192 add -A moved four new files into the staged list")
    local(removed).write_bytes(original)
    check(prefix,rows+b"?? "+removed+b"\0")
    print("PASS play.py reported as staged deletion and untracked file")
    local(folder+b"deep/c.rt").write_bytes(b"third")
    check(prefix,rows+b"?? "+folder+b"deep/c.rt\0?? "+removed+b"\0")
    print("PASS staged descendants keep new sibling individually visible")
    git("update-ref","refs/heads/review-2",tip)
    git("symbolic-ref","HEAD","refs/heads/review-2")
    check(prefix,rows+b"?? "+folder+b"deep/c.rt\0?? "+removed+b"\0",b"review-2")
    print("PASS same commit on review-2 changes only the branch header")
