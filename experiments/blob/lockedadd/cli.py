"""Register a locked sibling and local branch in a private stable layout."""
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
from linkednew.cli import create as register
from worktreelock.cli import encode, listing


def create(dest,name,reason):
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
    if not reason or listing().count(b"\0\0")>=128:
        raise ValueError("missing reason or full registry")
    row = subprocess.check_output([HERE.parent/"worktreelist/candidate"],
                                  input=packet((os.fsencode(root),sibling,dest),line))
    body,locked = encode(row,reason)
    path = admin/"locked"
    suffix = (os.fsencode(path),reason,body)
    def check(values,current):
        subprocess.run([HERE/"candidate"],input=packet((*values,*suffix),current),check=True)
    check((*fields,sibling),body)
    register(dest,name)
    with path.open("xb") as stream:
        stream.write(body)
    actual = (regular(base/"HEAD",80),source,regular(heads/os.fsdecode(source),41),dest,
              regular(target,41),regular(root/".git"),regular(admin/"gitdir"),a,m,
              regular(admin/"commondir",6),regular(admin/"HEAD",80))
    check(actual,regular(path,256))
    if actual!=(*fields,sibling) or locked not in listing():
        raise ValueError("changed worktree")


if __name__=="__main__":
    args = sys.argv[1:]
    if args[:4]!=["worktree","add","--no-checkout","--lock"]:
        sys.exit(2)
    rest = args[4:]
    reason = b"added with --lock"
    if len(rest)==6 and rest[0]=="--reason":
        reason = os.fsencode(rest[1])
        rest = rest[2:]
    if len(rest)!=4 or rest[0]!="-b" or rest[3]!="HEAD":
        sys.exit(2)
    try:
        create(os.fsencode(rest[1]),rest[2],reason)
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
