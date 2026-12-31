"""Create an empty detached sibling in a private, stable, no-reflog repository."""
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from looseread.read import read


def packet(fields,oid):
    return b"".join(len(v).to_bytes(2,"big")+v for v in fields)+oid


def create(name,oid):
    repo = Path.cwd()
    if repo.name!="repo" or not re.fullmatch("[a-z][a-z0-9-]{0,62}",name) or name=="repo":
        raise ValueError("expected a simple sibling name")
    base = repo/".git"
    registry = base/"worktrees"
    admin = registry/name
    root = repo.parent/name
    marker = root/".git"
    if not stat.S_ISDIR(base.lstat().st_mode) or os.path.lexists(base/"logs"):
        raise ValueError("expected a private primary without logs")
    if os.path.lexists(registry) and not stat.S_ISDIR(registry.lstat().st_mode):
        raise ValueError("unexpected worktree registry")
    if os.path.lexists(admin) or os.path.lexists(root):
        raise FileExistsError("occupied destination")
    a,m = map(os.fsencode,(admin,marker))
    if any(b"\n" in p or b"\r" in p for p in (a,m)):
        raise ValueError("unsupported absolute path")
    file,back,common = b"gitdir: "+a+b"\n",m+b"\n",b"../..\n"
    data = packet((file,back,a,m,common),oid)
    head = subprocess.check_output([HERE/"candidate"],input=data)
    if read(base/"objects",oid)[0]!=b"commit":
        raise ValueError("expected a loose commit")
    registry.mkdir(mode=0o700,exist_ok=True)
    admin.mkdir(mode=0o700)
    (admin/"refs").mkdir(mode=0o700)
    root.mkdir(mode=0o700)
    for path,body in ((admin/"gitdir",back),(admin/"commondir",common),
                      (admin/"HEAD",head),(marker,file)):
        with path.open("xb") as stream:
            stream.write(body)


if __name__=="__main__":
    if len(sys.argv)!=7 or sys.argv[1:5]!=["worktree","add","--detach","--no-checkout"]:
        sys.exit(2)
    try:
        create(sys.argv[5],os.fsencode(sys.argv[6]))
    except (ValueError,OSError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
