"""Unlock one registered sibling in the private stable layout."""
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from linkedhead.cli import regular
from linkedattach.cli import packet
from worktreelock.cli import listing, directory


def records(admin,link):
    return (regular(link),regular(admin/"gitdir"),os.fsencode(admin),os.fsencode(link),
            regular(admin/"commondir",6),os.fsencode(admin/"locked"))


def remove(admin,dfd,stream,saved):
    identity = os.fstat(stream.fileno())
    current = os.stat("locked",dir_fd=dfd,follow_symlinks=False)
    if not os.path.samestat(admin.lstat(),os.fstat(dfd)) or not os.path.samestat(identity,current):
        raise ValueError("replaced marker or directory")
    if current.st_nlink!=1 or os.pread(stream.fileno(),257,0)!=saved:
        raise ValueError("changed marker")
    os.unlink("locked",dir_fd=dfd)


def unlock(name):
    if name=="repo" or not re.fullmatch("[a-z][a-z0-9-]{0,62}",name):
        raise ValueError("expected a simple sibling name")
    repo = Path.cwd()
    admin = repo/".git/worktrees"/name
    root = repo.parent/name
    link = root/".git"
    listing()
    directory(root)
    directory(admin)
    dfd = os.open(admin,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        fd = os.open("locked",os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW,dir_fd=dfd)
        with os.fdopen(fd,"rb",buffering=0) as stream:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise ValueError("expected regular marker")
            saved = stream.read(257)
            if len(saved)>256:
                raise ValueError("oversized marker")
            fields = records(admin,link)
            listing()
            current = os.pread(fd,257,0)
            data = packet((*fields,saved[:-1],saved),current)
            subprocess.run([HERE/"candidate"],input=data,check=True)
            if records(admin,link)!=fields:
                raise ValueError("changed links")
            remove(admin,dfd,stream,saved)
    finally:
        os.close(dfd)


if __name__=="__main__":
    if len(sys.argv)!=4 or sys.argv[1:3]!=["worktree","unlock"]:
        sys.exit(2)
    try:
        unlock(sys.argv[3])
    except (OSError,ValueError,subprocess.CalledProcessError):
        sys.exit(128)
