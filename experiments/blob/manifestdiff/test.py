"""Check Git reports for every subset of a three-file source edit."""
import os
from pathlib import Path
import subprocess
import tempfile

checker = Path.cwd()/"candidate"
env = dict(PATH="/git:/usr/bin:/bin", GIT_EXEC_PATH="/git",
           GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL="/dev/null")
for role in ("AUTHOR","COMMITTER"):
    for key,value in (("NAME","Test"),("EMAIL","test@example.org"),("DATE","1117148400 +0000")):
        env[f"GIT_{role}_{key}"] = value


def git(*args):
    return subprocess.run(["/git/git",*args],env=env,capture_output=True,check=True).stdout


def packet(rows):
    return bytes([len(rows)])+b"".join(len(p).to_bytes(2,"big")+len(b).to_bytes(2,"big")+p+b
                                      for p,b in rows)


def check(x,y,raw,ok=False):
    data = packet(x)+packet(y)+raw
    p = subprocess.run([checker],input=data,capture_output=True,timeout=30)
    assert (p.returncode,p.stdout)==(0 if ok else 2,b""),(len(data),p.returncode,p.stderr[:100])
    return len(data)


def commit(rows,parent=None):
    for path,body in rows:
        f = Path(os.fsdecode(path))
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_bytes(body)
        f.chmod(0o644)
    git("add","--",".")
    args = ["-p",parent] if parent else []
    return git("commit-tree",git("write-tree").strip(),*args,"-m","source").strip()


def row(p):
    return b"M\0"+p+b"\0"


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    git("init","-q","--template=","--object-format=sha1")
    paths = [b"specs/Lib.antt",b"src/lib.rt",b"z\t\n\xff"]
    old = list(zip(paths,[b"text",b"",b"\0A"]))
    root = commit(old)
    revisions,reports = [],[]
    for mask in range(8):
        new = [(p,[b"Text",b"\0",b"\0B"][i] if mask & (1<<i) else b)
               for i,(p,b) in enumerate(old)]
        child = commit(new,root)
        raw = git("diff","--no-renames","--name-status","-z",root,child,"--")
        assert raw == b"".join(row(p) for i,p in enumerate(paths) if mask & (1<<i))
        revisions.append(new)
        reports.append(raw)
    for i,new in enumerate(revisions):
        for j,raw in enumerate(reports):
            check(old,new,raw,i==j)
    print("PASS 8 Git reports accepted and 56 mismatched reports rejected")
    check(old,revisions[7],reports[3])
    print("PASS the two-file report fails when a third file changes")
    a,b = map(row,paths[:2])
    for bad in (b+a,a+a+b,a+b[:-1],a+b+b"x",a.replace(b"M",b"D")+b,
                a.replace(b"\0",b"\n")+b,a+b.replace(b"lib",b"Lib")):
        check(old,revisions[3],bad)
    print("PASS 7 ordering, delimiter, status and name mutations refused")
    for bad in ([],old[::-1],old+old[-1:],[(b".git/x",b"")],[(b"../x",b"")],
                [(b"x",bytes(10000))],[(b"%03d"%i,b"") for i in range(129)]):
        check(bad,bad,b"")
    check(old,old[:-1],b"")
    check(old[:-1],old,b"")
    check(old,old[:2]+[(b"zzz",b"\0A")],b"")
    print("PASS 10 unsupported or misaligned manifest pairs refused")
    names = [(b"a"*255+b"/")*15+b"b"*251+b"%03d"%i for i in range(128)]
    size = check([(p,bytes(9999)) for p in names],[(p,bytes(9998)+b"x") for p in names],
                 b"".join(map(row,names)),True)
    print(f"PASS 128 changed paths at 4094 bytes with 9999-byte bodies, {size} packet bytes")
