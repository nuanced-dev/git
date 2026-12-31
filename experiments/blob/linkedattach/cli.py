"""Create a sibling for an existing branch in a private, stable, no-reflog repository."""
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
from linkedhead.cli import regular


def packet(fields,oid):
    return b"".join(len(v).to_bytes(2,"big")+v for v in fields)+oid


def available(base,registry,head):
    locations = [base]
    if registry.exists():
        locations.extend(registry.iterdir())
    for directory in locations:
        if not stat.S_ISDIR(directory.lstat().st_mode):
            raise ValueError("unexpected administrative entry")
        for state in ("rebase-apply","rebase-merge","BISECT_START","MERGE_HEAD",
                      "CHERRY_PICK_HEAD","REVERT_HEAD","sequencer","HEAD.lock","logs"):
            if os.path.lexists(directory/state):
                raise ValueError("unsupported worktree state")
        value = regular(directory/"HEAD",80)
        if not re.fullmatch(rb"(ref: refs/heads/[a-z][a-z0-9-]{0,62}|[0-9a-f]{40})\n",value):
            raise ValueError("unsupported HEAD")
        if value==head:
            raise ValueError("branch already checked out")


def create(name,branch):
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
    if not re.fullmatch(rb"[a-z][a-z0-9-]{0,62}",branch):
        raise ValueError("expected a simple branch")
    heads = base/"refs/heads"
    if any(not stat.S_ISDIR(d.lstat().st_mode) for d in (base/"refs",heads)):
        raise ValueError("unexpected refs directory")
    if os.path.lexists(base/"packed-refs"):
        raise ValueError("expected only loose references")
    head = b"ref: refs/heads/"+branch+b"\n"
    ref = heads/os.fsdecode(branch)
    if os.path.lexists(ref.with_suffix(".lock")):
        raise ValueError("branch locked")
    available(base,registry,head)
    reference = regular(ref,41)
    data = packet((file,back,a,m,common,head,branch),reference)
    subprocess.run([HERE/"candidate"],input=data,check=True)
    oid = reference[:-1]
    if read(base/"objects",oid)[0]!=b"commit":
        raise ValueError("expected a loose commit")
    available(base,registry,head)
    if regular(ref,41)!=reference:
        raise ValueError("branch changed")
    registry.mkdir(mode=0o700,exist_ok=True)
    admin.mkdir(mode=0o700)
    (admin/"refs").mkdir(mode=0o700)
    root.mkdir(mode=0o700)
    for path,body in ((admin/"gitdir",back),(admin/"commondir",common),
                      (admin/"HEAD",head),(marker,file)):
        with path.open("xb") as stream:
            stream.write(body)


if __name__=="__main__":
    if len(sys.argv)!=6 or sys.argv[1:4]!=["worktree","add","--no-checkout"]:
        sys.exit(2)
    try:
        create(sys.argv[4],os.fsencode(sys.argv[5]))
    except (ValueError,OSError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
