"""Create a missing loose branch in a stable private primary repository."""
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from linkedhead.cli import regular
from linkedancestor.cli import packet as history


def packet(head,source,dest,proposed,chain):
    return b"".join(len(x).to_bytes(2,"big")+x for x in (head,source,dest,proposed))+chain


def create(dest,depth):
    base = Path.cwd()/".git"
    heads = base/"refs/heads"
    for d in (base,base/"refs",heads):
        if not stat.S_ISDIR(d.lstat().st_mode):
            raise ValueError("expected real directories")
    def snapshot():
        if any(os.path.lexists(base/p) for p in ("logs","packed-refs","HEAD.lock","commondir")):
            raise ValueError("unsupported repository state")
        head = regular(base/"HEAD",80)
        match = re.fullmatch(rb"ref: refs/heads/([a-z][a-z0-9-]{0,62})\n",head)
        if not match:
            raise ValueError("expected attached HEAD")
        source = match[1]
        if os.path.lexists(heads/os.fsdecode(source+b".lock")):
            raise ValueError("source locked")
        return head,source,regular(heads/os.fsdecode(source),41)

    if not re.fullmatch(rb"[a-z][a-z0-9-]{0,62}",dest):
        raise ValueError("expected simple name")
    head,source,line = snapshot()
    target = heads/os.fsdecode(dest)
    if os.path.lexists(target):
        raise FileExistsError("occupied branch")
    chain = history(base/"objects",line,depth)
    proposed = subprocess.check_output([HERE.parent/"linkedancestor/candidate"],input=chain)
    subprocess.run([HERE/"candidate"],input=packet(head,source,dest,proposed,chain),check=True)
    lock = target.with_suffix(".lock")
    with lock.open("xb") as stream:
        identity = os.fstat(stream.fileno())
        try:
            stream.write(proposed)
            stream.flush()
            os.fsync(stream.fileno())
            if snapshot()!=(head,source,line) or regular(lock,41)!=proposed:
                raise ValueError("changed input")
            if not os.path.samestat(identity,lock.lstat()):
                raise ValueError("changed lock")
            os.link(lock,target,follow_symlinks=False)
        finally:
            if os.path.lexists(lock) and os.path.samestat(identity,lock.lstat()):
                lock.unlink()


if __name__=="__main__":
    if len(sys.argv)!=4 or sys.argv[1]!="branch":
        sys.exit(2)
    match = re.fullmatch(r"HEAD~([0-9]{1,2})",sys.argv[3])
    if not match:
        sys.exit(128)
    try:
        create(os.fsencode(sys.argv[2]),int(match[1]))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
