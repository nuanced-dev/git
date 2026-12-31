"""Create an attached sibling, populate its index and check out all files."""
import hashlib
import os, re
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from linkednew.cli import create, packet, regular
from linkedpast.cli import root
from linkedread.cli import install
from linkedall.cli import export
from looseread.read import kernel, load


def checkout(dest,work):
    base = Path.cwd()/".git"
    create(dest,work)
    os.chdir(base.parent.parent/work)
    heads = base/"refs/heads"
    head = regular(base/"HEAD",80)
    source = head[16:-1]
    if not re.fullmatch(rb"[a-z][a-z0-9-]{0,62}",source):
        raise ValueError("unsupported source")
    reference = regular(heads/os.fsdecode(source),41)
    proposed = regular(heads/os.fsdecode(dest),41)
    sibling = regular(base/"worktrees"/work/"HEAD",80)
    name = kernel(b"\0"+proposed[:-1])
    raw = load(base/"objects",name)
    digest = hashlib.sha1(raw).hexdigest().encode()
    fields = (head,source,reference,dest,proposed,sibling,name,digest)
    tree = subprocess.check_output([HERE/"candidate"],input=packet(fields,raw))
    if root(0)!=(proposed,tree):
        raise ValueError("unexpected checkout root")
    install(0)
    if root(0)!=(proposed,tree):
        raise ValueError("changed checkout root")
    export()


if __name__=="__main__":
    if len(sys.argv)!=7 or sys.argv[1:4]!=["worktree","add","-b"] or sys.argv[6]!="HEAD":
        sys.exit(2)
    try:
        checkout(os.fsencode(sys.argv[4]),sys.argv[5])
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
