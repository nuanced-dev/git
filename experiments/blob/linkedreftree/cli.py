import hashlib
import zlib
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
from looseread.read import kernel, load, read


def resolve(request):
    root = Path.cwd()
    if not re.fullmatch("[a-z][a-z0-9-]{0,62}",root.name) or root.name=="repo":
        raise ValueError("unexpected worktree name")
    admin = root.parent
    for component in ("repo",".git","worktrees",root.name):
        admin /= component
        if not stat.S_ISDIR(admin.lstat().st_mode):
            raise ValueError("unexpected administrative directory")
    marker = root/".git"
    match = re.fullmatch(rb"refs/heads/([a-z][a-z0-9-]{0,62})",request)
    if not match:
        raise ValueError("expected a qualified simple branch")
    branch = match[1]
    base = root.parent/"repo/.git"
    heads = base/"refs/heads"
    for directory in (heads.parent,heads):
        if not stat.S_ISDIR(directory.lstat().st_mode):
            raise ValueError("unexpected refs directory")
    if os.path.lexists(base/"packed-refs"):
        raise ValueError("expected loose refs")
    fields = (regular(marker),regular(admin/"gitdir"),os.fsencode(admin),os.fsencode(marker),
              regular(admin/"commondir",6),request,branch)
    reference = regular(heads/os.fsdecode(branch),41)
    objects = base/"objects"
    name = kernel(b"\0"+reference[:-1])
    raw = load(objects,name)
    digest = hashlib.sha1(raw).hexdigest().encode()
    line = subprocess.check_output([HERE/"candidate"],input=packet(fields,reference+name+digest+raw))
    if read(objects,line[:-1])[0]!=b"tree" or regular(heads/os.fsdecode(branch),41)!=reference:
        raise ValueError("unexpected object or changed branch")
    return line


if __name__=="__main__":
    if len(sys.argv)!=4 or sys.argv[1:3]!=["rev-parse","--verify"]:
        sys.exit(2)
    arg = os.fsencode(sys.argv[3])
    if not arg.endswith(b"^{tree}"):
        sys.exit(128)
    try:
        sys.stdout.buffer.write(resolve(arg[:-7]))
    except (ValueError,OSError,zlib.error,subprocess.CalledProcessError):
        sys.exit(128)
