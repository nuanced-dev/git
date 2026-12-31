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
    return subprocess.check_output([HERE/"candidate"],input=packet(fields,reference))


if __name__=="__main__":
    if len(sys.argv)!=4 or sys.argv[1:3]!=["rev-parse","--verify"]:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(resolve(os.fsencode(sys.argv[3])))
    except (ValueError,OSError,subprocess.CalledProcessError):
        sys.exit(128)
