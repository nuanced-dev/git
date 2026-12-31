"""Tracked directory status for an unchanged set of regular paths."""
import hashlib
import re
import os
from pathlib import Path
import stat
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from linkedtree.cli import root
from linkedstage.cli import listing, regular
from treepath.cli import resolve
from largeblob.cli import blob


from linkedfiles.cli import select
from linkedmultistatus.cli import observe, working
from looseread.read import load


def traverse(objects,root):
    output = bytearray()
    remaining = 4096

    def walk(oid,prefix,level):
        nonlocal remaining
        if not remaining or level>16 or len(prefix)>4095 or not re.fullmatch(b"[0-9a-f]{40}",oid):
            raise ValueError("unsupported traversal")
        remaining -= 1
        name = oid[:2]+b"/"+oid[2:]
        raw = load(objects,name)
        digest = hashlib.sha1(raw).hexdigest().encode()
        request = len(prefix).to_bytes(2,"big")+prefix+oid+name+digest+raw
        child.stdin.write(len(request).to_bytes(4,"big")+request)
        child.stdin.flush()
        size = child.stdout.read(4)
        if len(size)!=4:
            raise ValueError("invalid tree")
        n = int.from_bytes(size,"big")
        if n>357*4404:
            raise ValueError("oversized response")
        data = child.stdout.read(n)
        if len(data)!=n or (data and data[-1]!=0):
            raise ValueError("short response")
        for row in data.split(b"\0")[:-1]:
            if row.startswith(b"040000 tree "):
                walk(row[12:52],row[53:]+b"/",level+1)
            elif row.startswith(b"100644 blob ") and len(output)+len(row)+1<=16777216:
                output.extend(row+b"\0")
            else:
                raise ValueError("unsupported row")

    with subprocess.Popen([HERE.parent/"recursivetree/candidate"],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as child:
        walk(root,b"",1)
        child.stdin.close()
        if child.wait():
            raise ValueError("tree reader failed")
    return output


def files(objects,root):
    result = {}
    prev = b""
    for line in bytes(traverse(objects,root)).split(b"\0")[:-1]:
        path = line[53:]
        if not prev < path or len(path)>4094:
            raise ValueError("unsupported listing")
        result[path] = line[12:52]
        prev = path
    return result


def packet(prefix,line,names,records):
    fields = [prefix,line]+[name+b"\0" for name in names]+[v for record in records for v in record]
    return len(names).to_bytes(2,"big")+b"".join(len(v).to_bytes(4,"big")+v for v in fields)


def status(query):
    if not query.endswith(b"/"):
        raise ValueError("expected a directory with trailing slash")
    prefix = query[:-1]
    line,rows = root(),listing()
    names = select([query]).split(b"\0")[:-1]
    if not 1<=len(names)<=128:
        raise ValueError("expected 1 to 128 files")
    objects = Path.cwd().parent/"repo/.git/objects"
    folder,oid = resolve(objects,line[:-1]+b":"+prefix)
    if not folder or names!=[query+p for p in files(objects,oid)]:
        raise ValueError("directory membership changed")
    records = [observe(name,line,rows) for name in names]
    result = subprocess.check_output([HERE/"candidate"],input=packet(prefix,line,names,records))
    for f in records:
        if working(f[0])!=(bool(f[6][0]),f[7]):
            raise ValueError("changed working file")
    if listing()!=rows or root()!=line:
        raise ValueError("changed checkout")
    return result


if __name__=="__main__":
    flags = ["--literal-pathspecs","status","--porcelain=v1","-z","--untracked-files=no","--"]
    if sys.argv[1:-1]!=flags:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(status(os.fsencode(sys.argv[-1])))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
