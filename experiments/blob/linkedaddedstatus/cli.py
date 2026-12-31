"""Linked directory status with staged additions and deletions and hidden untracked files."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from linkeddirstatus.cli import root, listing, select, resolve, files, observe, working, packet


from linkeddeletedstatus.cli import deletion
from largeblob.cli import blob


def addition(prefix,path,rows,objects,head):
    row, = [r+b"\0" for r in rows.split(b"\0") if r[50:]==path]
    oid = row[7:47]
    present,data = working(path)
    fields = [prefix,path,oid,row,blob(objects,oid),bytes([present]),data,*head]
    return b"".join(len(f).to_bytes(4,"big")+f for f in fields),(present,data)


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
    union = sorted(set(head)|set(names))
    if not 1<=len(union)<=128:
        raise ValueError("unsupported directory size")
    retained = [p for p in names if p in head]
    records = [observe(name,line,rows) for name in retained]
    changes = {}
    if records:
        data = subprocess.check_output([HERE.parent/"linkeddirstatus/candidate"],
                                       input=packet(prefix,line,retained,records))
        if data and not data.endswith(b"\0"):
            raise ValueError("truncated status")
        for row in data.split(b"\0")[:-1]:
            if row[3:] not in retained or row[3:] in changes:
                raise ValueError("unexpected row")
            changes[row[3:]] = row+b"\0"
    for path in head:
        if path not in names:
            changes[path] = subprocess.check_output([HERE.parent/"linkeddeletedstatus/candidate"],
                                                     input=deletion(prefix,line,path,names))
    added = {}
    for path in names:
        if path not in head:
            request,added[path] = addition(prefix,path,rows,objects,head)
            changes[path] = subprocess.check_output([HERE/"candidate"],input=request)
    if any(working(p)!=snapshot for p,snapshot in added.items()):
        raise ValueError("changed added file")
    for f in records:
        if working(f[0])!=(bool(f[6][0]),f[7]):
            raise ValueError("changed working file")
    if listing()!=rows or root()!=line:
        raise ValueError("changed checkout")
    return b"".join(changes.get(p,b"") for p in union)


if __name__=="__main__":
    flags = ["--literal-pathspecs","status","--porcelain=v1","-z","--untracked-files=no","--no-renames","--"]
    if sys.argv[1:-1]!=flags:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(status(os.fsencode(sys.argv[-1])))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
