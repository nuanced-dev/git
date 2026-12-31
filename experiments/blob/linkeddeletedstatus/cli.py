"""Linked directory status with staged deletions and hidden untracked files."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from linkeddirstatus.cli import root, listing, select, resolve, files, observe, working, packet


def deletion(prefix,line,path,names):
    fields = [prefix,line,path,line[:-1]+b":"+path,*names]
    return b"".join(len(f).to_bytes(2,"big")+f for f in fields)


def status(query):
    if not query.endswith(b"/"):
        raise ValueError("expected trailing slash")
    prefix = query[:-1]
    line,rows = root(),listing()
    names = select([query]).split(b"\0")[:-1]
    objects = Path.cwd().parent/"repo/.git/objects"
    folder,oid = resolve(objects,line[:-1]+b":"+prefix)
    if not folder:
        raise ValueError("expected HEAD directory")
    head = [query+p for p in files(objects,oid)]
    if not 1<=len(head)<=128 or not set(names).issubset(head):
        raise ValueError("unsupported directory or staged addition")
    records = [observe(name,line,rows) for name in names]
    changes = {}
    if records:
        data = subprocess.check_output([HERE.parent/"linkeddirstatus/candidate"],
                                       input=packet(prefix,line,names,records))
        if data and not data.endswith(b"\0"):
            raise ValueError("truncated status")
        for row in data.split(b"\0")[:-1]:
            if row[3:] not in names or row[3:] in changes:
                raise ValueError("unexpected row")
            changes[row[3:]] = row+b"\0"
    for path in head:
        if path not in names:
            changes[path] = subprocess.check_output([HERE/"candidate"],
                                                     input=deletion(prefix,line,path,names))
    for f in records:
        if working(f[0])!=(bool(f[6][0]),f[7]):
            raise ValueError("changed working file")
    if listing()!=rows or root()!=line:
        raise ValueError("changed checkout")
    return b"".join(changes.get(p,b"") for p in head)


if __name__=="__main__":
    flags = ["--literal-pathspecs","status","--porcelain=v1","-z","--untracked-files=no","--no-renames","--"]
    if sys.argv[1:-1]!=flags:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(status(os.fsencode(sys.argv[-1])))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
