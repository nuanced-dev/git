"""Lock an existing sibling or list records in a private stable worktree layout."""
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


def encode(row,reason):
    if len(reason)>255 or reason.strip()!=reason or any(c<32 or c>126 for c in reason):
        raise ValueError("unsupported reason")
    if not row.endswith(b"\0\0"):
        raise ValueError("expected porcelain row")
    data = subprocess.check_output([HERE/"candidate"],input=packet((row[:-1],),reason))
    n = len(reason)+1 if reason else 0
    return data[:n],data[n:]


def listing(target=None,reason=b""):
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
    pending = None
    for root,admin in entries:
        directory(admin)
        directory(root)
        if os.path.lexists(admin/"HEAD.lock"):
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
        row = subprocess.check_output([HERE.parent/"worktreelist/candidate"],input=packet((path,head,branch),ref))
        lock = admin/"locked"
        if os.path.lexists(lock):
            if admin==base or target==root.name:
                raise ValueError("already locked")
            saved = regular(lock,256)
            marker,row = encode(row,saved[:-1])
            if marker!=saved:
                raise ValueError("unsupported marker")
        elif admin!=base and target==root.name:
            marker,row = encode(row,reason)
            pending = lock,marker
        rows.append(row)
    if target is None:
        return b"".join(rows)
    if pending is None:
        raise ValueError("missing sibling")
    lock,marker = pending
    with lock.open("xb") as stream:
        stream.write(marker)
    return b""


if __name__=="__main__":
    args = sys.argv[1:]
    try:
        if args==["worktree","list","--porcelain","-z"]:
            sys.stdout.buffer.write(listing())
        elif len(args)==3 and args[:2]==["worktree","lock"]:
            listing(args[2])
        elif len(args)==5 and args[:3]==["worktree","lock","--reason"]:
            listing(args[4],os.fsencode(args[3]))
        else:
            sys.exit(2)
    except (OSError,ValueError,subprocess.CalledProcessError):
        sys.exit(128)
