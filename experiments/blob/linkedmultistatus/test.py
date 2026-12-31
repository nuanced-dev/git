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




flags = ["--literal-pathspecs","status","--porcelain=v1","-z","--untracked-files=no","--"]
os.environ["GIT_OPTIONAL_LOCKS"] = "0"

def run(root,paths,status=0):
    r = subprocess.run([sys.executable,"-B",here/"cli.py",*flags,*paths],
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
    site,rust = "site/build.mjs","blob/recursivetree/main.rs"
    indexes = [repo/".git/worktrees"/r.name/"index" for r in (attached,detached)]
    for checkout in (attached,detached):
        git("-C",checkout,"read-tree","HEAD")
    reader,writer = "blob/trees/read.rs","blob/trees/main.rs"
    names = (rust,writer,reader,site)
    git("-C",attached,"checkout-index","--",*names)
    prior = indexes[1].read_bytes()
    a,b = attached/rust,attached/site
    x,y = a.read_bytes(),b.read_bytes()

    def compare(label,paths,states):
        before = [p.read_bytes() for p in indexes]
        expected = b"".join(xy+b" "+path.encode()+b"\0" for path,xy in zip(sorted(paths),states,strict=True) if xy)
        for order in (paths,tuple(reversed(paths))):
            result = run(attached,order)
            assert result==git("-C",attached,*flags,*order)==expected,(result,expected)
        assert before==[p.read_bytes() for p in indexes]
        print("MATCH",label,len(paths),"paths",repr(expected))

    compare("clean",names,[b""]*4)
    b.write_bytes(y+b"\n// edit\n")
    compare("site",(site,),[b" M"])
    a.write_bytes(x+b"\n// edit\n")
    compare("both",(site,rust),[b" M",b" M"])
    (attached/writer).write_bytes(b"// staged\n")
    git("-C",attached,"add","--",rust,writer)
    compare("staged",(site,writer,rust),[b"M ",b"M ",b" M"])
    a.write_bytes(x)
    compare("mixed",names,[b"MM",b"M ",b"",b" M"])
    git("-C",attached,"add","--",site)
    b.unlink()
    (attached/reader).unlink()
    compare("deleted",names,[b"MM",b"M ",b" D",b"MD"])
    run(attached,(),128)
    run(attached,(site,)*129,128)
    b.symlink_to(a)
    run(attached,(site,rust),128)
    b.unlink()
    run(attached,(rust,rust),128)
    run(detached,(site,rust),128)
    saved = indexes[0].read_bytes()
    indexes[0].write_bytes(saved[:-1]+bytes([saved[-1]^1]))
    run(attached,(rust,site),128)
    indexes[0].write_bytes(saved)
    print("PASS symlink, duplicate, missing stage and bad checksum refused")
    os.chdir(attached)
    line,rows = cli.root(),cli.listing()
    left,right = [cli.observe(name.encode(),line,rows) for name in (rust,site)]
    middle = cli.observe(writer.encode(),line,rows)
    for fields in [right+left,left+left,left+right+middle,left+middle+middle]:
        r = subprocess.run([here/"candidate"],input=cli.packet([line]+fields),capture_output=True)
        assert (r.returncode,r.stdout)==(2,b"")
    for pos in (1,2,3,9,10,11,14,17,18,19,22):
        bad = left+middle+right
        bad[pos] = bad[pos]+b"!"
        r = subprocess.run([here/"candidate"],input=cli.packet([line]+bad),capture_output=True)
        assert (r.returncode,r.stdout)==(2,b"")
    print("PASS wrong order and malformed inputs refused without partial output")
    assert [f.read_bytes() for f in indexes]==[saved,prior] and (repo/".git/HEAD").read_bytes()==primary
    assert a.read_bytes()==x and not b.exists()
    print("PASS twelve Git comparisons across one to four paths with indexes preserved")
    fields,expected = [line],b""
    for number in range(128):
        name = f"probe/{number:03d}".encode()
        fields.extend([name,line[:-1]+b":"+name,left[2],left[3][:50]+name+b"\0",*left[4:]])
        expected += b"MM "+name+b"\0"
    full = cli.packet(fields)
    assert subprocess.check_output([here/"candidate"],input=full)==expected
    for packet in (full[:-1],full+b"!",b"\0\0",b"\0\x81"+full[2:]):
        r = subprocess.run([here/"candidate"],input=packet,capture_output=True)
        assert (r.returncode,r.stdout)==(2,b"")
    print("PASS 128 synthetic rows and packet boundary checks")
