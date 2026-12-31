"""Create a locked sibling, populate its index and check out all files."""
import hashlib
import os, re
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from lockedadd.cli import create, packet, regular
from linkedpast.cli import root
from linkedread.cli import install
from linkedall.cli import export
from looseread.read import kernel, load


def checkout(dest,work,reason):
    base = Path.cwd()/".git"
    create(dest,work,reason)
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
    admin = base/"worktrees"/work
    marker = Path.cwd()/".git"
    lock = admin/"locked"
    body = reason+b"\n"
    def checked_root():
        fields = (head,source,reference,dest,proposed,regular(marker),regular(admin/"gitdir"),
                  os.fsencode(admin),os.fsencode(marker),regular(admin/"commondir",6),
                  sibling,os.fsencode(lock),reason,body,regular(lock,256),name,digest)
        return subprocess.check_output([HERE/"candidate"],input=packet(fields,raw))
    tree = checked_root()
    if root(0)!=(proposed,tree):
        raise ValueError("unexpected checkout root")
    install(0)
    if root(0)!=(proposed,tree) or checked_root()!=tree:
        raise ValueError("changed checkout root or lock")
    export()
    if checked_root()!=tree or root(0)!=(proposed,tree):
        raise ValueError("changed checkout root or lock")


if __name__=="__main__":
    args = sys.argv[1:]
    if args[:3]!=["worktree","add","--lock"]:
        sys.exit(2)
    rest = args[3:]
    reason = b"added with --lock"
    if len(rest)==6 and rest[0]=="--reason":
        reason = os.fsencode(rest[1])
        rest = rest[2:]
    if len(rest)!=4 or rest[0]!="-b" or rest[3]!="HEAD":
        sys.exit(2)
    try:
        checkout(os.fsencode(rest[1]),rest[2],reason)
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
