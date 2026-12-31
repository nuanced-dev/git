"""Register a fresh sibling and local branch in a private stable layout."""
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from linkedattach.cli import available, create as attach, packet
from linkedhead.cli import regular
from newbranch.cli import create as branch


def create(dest,name):
    repo = Path.cwd()
    if repo.name!="repo" or not re.fullmatch("[a-z][a-z0-9-]{0,62}",name) or name=="repo":
        raise ValueError("expected a simple sibling name")
    if not re.fullmatch(rb"[a-z][a-z0-9-]{0,62}",dest):
        raise ValueError("expected a simple branch name")
    base = repo/".git"
    registry = base/"worktrees"
    admin = registry/name
    root = repo.parent/name
    heads = base/"refs/heads"
    for directory in (base,base/"refs",heads,registry):
        if directory==registry and not os.path.lexists(directory):
            continue
        if not stat.S_ISDIR(directory.lstat().st_mode):
            raise ValueError("unexpected directory")
    target = heads/os.fsdecode(dest)
    if any(os.path.lexists(p) for p in (root,admin,target,target.with_suffix(".lock"))):
        raise FileExistsError("occupied destination")
    a,m = map(os.fsencode,(admin,root/".git"))
    if any(b"\n" in p or b"\r" in p for p in (a,m)):
        raise ValueError("unsupported path")
    head = regular(base/"HEAD",80)
    match = re.fullmatch(rb"ref: refs/heads/([a-z][a-z0-9-]{0,62})\n",head)
    if not match:
        raise ValueError("expected attached HEAD")
    source = match[1]
    line = regular(heads/os.fsdecode(source),41)
    sibling = b"ref: refs/heads/"+dest+b"\n"
    available(base,registry,sibling)
    fields = (head,source,line,dest,line,b"gitdir: "+a+b"\n",m+b"\n",a,m,b"../..\n")
    subprocess.run([HERE/"candidate"],input=packet(fields,sibling),check=True)
    branch(dest)
    if regular(target,41)!=line:
        raise ValueError("unexpected new ref")
    attach(name,dest)


if __name__=="__main__":
    if len(sys.argv)!=8 or sys.argv[1:5]!=["worktree","add","--no-checkout","-b"] or sys.argv[7]!="HEAD":
        sys.exit(2)
    try:
        create(os.fsencode(sys.argv[5]),sys.argv[6])
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
