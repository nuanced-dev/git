"""Pinned absolute links in a private, stable sibling worktree layout."""
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess
import sys


def regular(path,limit=4096):
    fd = os.open(path,os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd,"rb") as stream:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("expected regular file")
        data = stream.read(limit+1)
        if len(data)>limit:
            raise ValueError("oversized file")
        return data


def listing():
    root = Path.cwd()
    if not re.fullmatch("[a-z][a-z0-9-]{0,62}",root.name) or root.name=="repo":
        raise ValueError("unexpected worktree name")
    admin = root.parent
    for component in ("repo",".git","worktrees",root.name):
        admin /= component
        if not stat.S_ISDIR(admin.lstat().st_mode):
            raise ValueError("unexpected administrative directory")
    marker = root/".git"
    fields = (regular(marker),regular(admin/"gitdir"),os.fsencode(admin),os.fsencode(marker))
    packet = b"".join(len(x).to_bytes(2,"big")+x for x in fields)
    here = Path(__file__).resolve().parent
    subprocess.run([here/"linkedstage"],input=packet+regular(admin/"commondir",6),check=True)
    path = admin/"index"
    try:
        data = regular(path,1048576)
    except FileNotFoundError:
        return b""
    if len(data)<32 or hashlib.sha1(data[:-20]).digest()!=data[-20:]:
        raise ValueError("invalid index checksum")
    return subprocess.check_output([here/"bigstage"],input=data[:-20])


if __name__=="__main__":
    if sys.argv[1:]!=["ls-files","-sz"]:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(listing())
    except (ValueError,OSError,subprocess.CalledProcessError):
        sys.exit(128)
