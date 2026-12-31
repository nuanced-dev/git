"""List a stable primary and its registered siblings in a private loose-ref layout."""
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


def directory(path):
    if not stat.S_ISDIR(path.lstat().st_mode):
        raise ValueError("unexpected directory")


def listing():
    repo = Path.cwd()
    base = repo/".git"
    heads = base/"refs/heads"
    for d in (base,base/"refs",heads):
        directory(d)
    if repo.name!="repo" or any(os.path.lexists(base/p) for p in ("commondir","packed-refs")):
        raise ValueError("expected primary with loose refs")
    registry = base/"worktrees"
    entries = [(repo,base)]
    if os.path.lexists(registry):
        directory(registry)
        for admin in sorted(registry.iterdir(),key=lambda d:os.fsencode(d.name)):
            if len(entries)>=128 or not re.fullmatch("[a-z][a-z0-9-]{0,62}",admin.name) or admin.name=="repo":
                raise ValueError("unsupported worktree")
            entries.append((repo.parent/admin.name,admin))
    rows = []
    for root,admin in entries:
        directory(admin)
        directory(root)
        if any(os.path.lexists(admin/f) for f in ("locked","HEAD.lock")):
            raise ValueError("locked worktree")
        head = regular(admin/"HEAD",80)
        branch = b""
        ref = head
        if head.startswith(b"ref: "):
            m = re.fullmatch(rb"ref: refs/heads/([a-z][a-z0-9-]{0,62})\n",head)
            if not m:
                raise ValueError("unsupported symbolic HEAD")
            branch = m[1]
            ref = regular(heads/os.fsdecode(branch),41)
        if admin!=base:
            marker = root/".git"
            fields = (regular(marker),regular(admin/"gitdir"),os.fsencode(admin),
                      os.fsencode(marker),regular(admin/"commondir",6),head,branch)
            if subprocess.check_output([HERE.parent/"linkedhead/candidate"],input=packet(fields,ref))!=ref:
                raise ValueError("unexpected revision")
        path = os.fsencode(root)
        if len(path)>4096:
            raise ValueError("long path")
        rows.append(subprocess.check_output([HERE/"candidate"],input=packet((path,head,branch),ref)))
    return b"".join(rows)


if __name__=="__main__":
    if sys.argv[1:]!=["worktree","list","--porcelain","-z"]:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(listing())
    except (OSError,ValueError,subprocess.CalledProcessError):
        sys.exit(128)
