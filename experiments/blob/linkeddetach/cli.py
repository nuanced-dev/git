"""Check out the attached primary revision in a fresh detached sibling."""
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from linkedcreate.cli import create, packet
from linkedhead.cli import regular
from linkedpast.cli import root
from linkedread.cli import install
from linkedall.cli import export
from looseread.read import kernel, load


def snapshot(base):
    heads = base/"refs/heads"
    for directory in (base,base/"refs",heads):
        if not stat.S_ISDIR(directory.lstat().st_mode):
            raise ValueError("unexpected directory")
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


def checkout(work):
    base = Path.cwd()/".git"
    before = snapshot(base)
    reference = before[2]
    name = kernel(b"\0"+reference[:-1])
    raw = load(base/"objects",name)
    digest = hashlib.sha1(raw).hexdigest().encode()
    def verify(sibling):
        data = packet((*before,sibling,name,digest),raw)
        return subprocess.check_output([HERE/"candidate"],input=data)
    tree = verify(reference)
    create(work,reference[:-1])
    os.chdir(base.parent.parent/work)
    sibling = regular(base/"worktrees"/work/"HEAD",41)
    if verify(sibling)!=tree or root(0)!=(reference,tree) or snapshot(base)!=before:
        raise ValueError("unexpected checkout root")
    install(0)
    if root(0)!=(reference,tree) or snapshot(base)!=before:
        raise ValueError("changed checkout root")
    export()


if __name__=="__main__":
    if len(sys.argv)!=6 or sys.argv[1:4]!=["worktree","add","--detach"] or sys.argv[5]!="HEAD":
        sys.exit(2)
    try:
        checkout(sys.argv[4])
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
