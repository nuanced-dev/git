"""Independent staged transitions in a disposable Git repository."""
import itertools
import os
from pathlib import Path
import subprocess
import tempfile

CHECK = Path(__file__).resolve().with_name("candidate")
for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]


def git(*args):
    return subprocess.run(["/git/git",*args],capture_output=True,check=True).stdout


def packet(rows):
    return len(rows).to_bytes(2,"big")+b"".join(
        bytes([len(i)])+len(p).to_bytes(2,"big")+i+p for p,i in rows)


def check(old, edits, new, ok=True):
    data = packet(old)+packet(edits)+packet(new)
    result = subprocess.run([CHECK],input=data,capture_output=True)
    assert result.returncode == (0 if ok else 2) and not result.stdout, (old,edits,new,result)


def staged():
    rows = []
    for row in git("ls-files","--stage","-z").split(b"\0")[:-1]:
        prefix,p = row.split(b"\t",1)
        mode,i,stage = prefix.split()
        assert (mode,stage) == (b"100644",b"0")
        rows.append((p,bytes.fromhex(i.decode())))
    return rows


def transition(paths):
    before = staged()
    request = [(p,bytes.fromhex(git("hash-object","--",p).decode())
                if os.path.exists(p) else b"") for p in paths]
    assert git("--literal-pathspecs","add","--",*paths) == b""
    after = staged()
    check(before,request,after)
    return before,request,after


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    git("init","-q","--object-format=sha1")
    Path("d").mkdir()
    raw = b"d/\xff\t"
    for name in [b"a",b"a.c",raw,b"z"]:
        Path(os.fsdecode(name)).write_bytes(name)
    transition([b"z",raw,b"a",b"a.c"])
    Path("a").unlink()
    Path("a.c").write_bytes(b"edit\0")
    Path("new").write_bytes(b"")
    old,edits,new = transition([b"new",b"a",b"a.c"])
    transition([raw])
    os.unlink(raw)
    transition([raw])
    print("PASS 4 Git transitions including mixed edits, repeated staging and deletion")
    x,y = old[0][1],old[1][1]
    for bad in [new[1:],new[:-1],new+[(b"zz",x)],old,new[::-1],new+new[-1:],
                [(p,y if p==raw else i) for p,i in new],
                [(p,x if p==b"a.c" else i) for p,i in new],
                [old[0]]+new,[(p,dict(new).get({raw:b"z",b"z":raw}.get(p,p))) for p,i in new]]:
        check(old,edits,bad,False)
    for bad in [[],edits+edits[:1],edits+[(b"gone",b"")],edits+[(b"z",b"x")]]:
        check(old,bad,new,False)
    check(old[::-1],edits,new,False)
    print("PASS 15 malformed or incorrect transitions refused, including swapped IDs")
    paths = [b"a",b"b",b"c"]
    old = [(b"a",x),(b"b",y)]
    for ids in itertools.product([None,x,y],repeat=3):
        proposal = [(p,i) for p,i in zip(paths,ids) if i]
        check(old,[(b"a",b""),(b"c",x)],proposal,ids==(None,y,x))
    print("PASS exactly 1 of 27 proposals accepted for a fixed delete and add")
    full = [(f"f{i:03}".encode(),x) for i in range(128)]
    changes = [(p,y) for p,_ in full[::8]]
    final = sorted((dict(full)|dict(changes)).items())
    check(full,changes,final)
    check(full,changes,final[:-1],False)
    print("PASS 128 entries and 16 edits, loss of the final sibling detected")
