"""Compare edits of the M92 sources recovered by pinned Git in a temporary repository."""
from pathlib import Path
import subprocess
import tempfile

here = Path.cwd()
env = dict(PATH="/git:/usr/bin:/bin",GIT_EXEC_PATH="/git",
           GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL="/dev/null")
for role in ("AUTHOR","COMMITTER"):
    for key,value in (("NAME","Test"),("EMAIL","test@example.org"),("DATE","1117148400 +0000")):
        env[f"GIT_{role}_{key}"] = value


def git(*args):
    return subprocess.run(["/git/git",*args],cwd=repo,env=env,capture_output=True,check=True).stdout


def check(x,y,i,a,b,ok=False):
    packet = i.to_bytes(2,"big")+bytes([a,b])+len(x).to_bytes(2,"big")+x+y
    p = subprocess.run([here/"candidate"],input=packet,capture_output=True,timeout=20)
    assert (p.returncode,p.stdout)==(0 if ok else 2,b""),(i,a,b,p.returncode,p.stderr[:120])


def commit(files,parent=None):
    for name,body in files.items():
        p = repo/name
        p.parent.mkdir(exist_ok=True)
        p.write_bytes(body)
        p.chmod(0o644)
    git("add","--",".")
    args = ["-p",parent] if parent else []
    return git("commit-tree",git("write-tree").strip(),*args,"-m","fixture").strip().decode()


with tempfile.TemporaryDirectory() as tmp:
    repo = Path(tmp)
    git("init","-q","--template=","--object-format=sha1")
    old,new,offset = {},{},{}
    for name,key in (("specs/Lib.antt","tag ≡ 2".encode()),("src/lib.rt",b"tag == 2")):
        y = (here/"reviewbuild"/name).read_bytes()
        assert y.count(key)==1
        offset[name] = y.index(key)+len(key)-1
        old[name],new[name] = y.replace(key,key[:-1]+b"1"),y
    root = commit(old)
    child = commit(new,root)
    extra = commit({name:body[:-1]+b"!" for name,body in new.items()},root)
    for target in (child,extra):
        assert git("diff","--name-status","--no-renames","-z",root,target,"--")==b"M\0specs/Lib.antt\0M\0src/lib.rt\0"
    for name,i in offset.items():
        x,y,z = [git("cat-file","blob",rev+":"+name) for rev in (root,child,extra)]
        assert (x,y)==(old[name],new[name])
        check(x,y,i,49,50,True)
        check(y,x,i,49,50)
        check(x,z,i,49,50)
        check(x,b"!"+y[1:],i,49,50)
        check(x,y,i-1,49,50)
        check(x,y,i,48,50)
        check(x,y,i,49,51)
        print(f"PASS {name} at byte {i} changes ASCII 1 to 2")
    print("PASS identical Git path reports, extra edits and reversed direction refused")

for i in (0,4999,9998):
    x = bytes(9999)
    y = x[:i]+b"\xff"+x[i+1:]
    check(x,y,i,0,255,True)
    check(y,x,i,255,0,True)
for x,y,i in [(b"",b"",0),(b"1",b"2",1),(b"1",b"2",65535),
              (b"1",b"2x",0),(b"1x",b"2",0),(b"1"*10000,b"2"+b"1"*9999,0)]:
    check(x,y,i,49,50)
check(b"1",b"1",0,49,49)
print("PASS 6 binary edits at the size limit and 7 invalid requests")
