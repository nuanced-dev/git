"""Check out a fresh branch at a first-parent revision in a private stable layout."""
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from linkedattach.cli import available, packet
from linkedhead.cli import regular
from pastbranch.cli import create as branch, history
from linkedexisting.cli import checkout


def create(dest,name,depth):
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
    chain = history(base/"objects",line,depth)
    proposed = subprocess.check_output([HERE.parent/"linkedancestor/candidate"],input=chain)

    def check(symref,value):
        fields = (symref,head,source,dest,value)
        subprocess.run([HERE/"candidate"],input=packet(fields,chain),check=True)
        if regular(base/"HEAD",80)!=head or regular(heads/os.fsdecode(source),41)!=line:
            raise ValueError("changed source")

    check(sibling,proposed)
    branch(dest,depth)
    if regular(target,41)!=proposed:
        raise ValueError("unexpected new ref")
    checkout(name,dest)
    check(regular(admin/"HEAD",80),regular(target,41))


if __name__=="__main__":
    if len(sys.argv)!=7 or sys.argv[1:4]!=["worktree","add","-b"]:
        sys.exit(2)
    revision = re.fullmatch(r"HEAD~([0-9]{1,2})",sys.argv[6])
    if not revision:
        sys.exit(128)
    try:
        create(os.fsencode(sys.argv[4]),sys.argv[5],int(revision[1]))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
