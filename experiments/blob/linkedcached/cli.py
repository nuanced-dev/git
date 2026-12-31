"""Compare a linked first-parent tree with the staged index."""
import bisect
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from linkedstage.cli import listing
from linkedpast.cli import root as historical
from looseread.read import load
from recursivediff.cli import source, row, depth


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


def staged():
    data = listing()
    entries = {}
    raw = []
    prev = b""
    for line in data.split(b"\0")[:-1]:
        p = line[50:]
        if not prev < p:
            raise ValueError("unordered index")
        entries[p] = line[7:47]
        raw.append(line+b"\0")
        prev = p
    if b"".join(raw)!=data:
        raise ValueError("truncated rows")
    return entries,raw


def batch(line,root,prev,old,new,raw,rows):
    data = len(prev).to_bytes(2,"big")+prev+source(old)+source(new)+len(raw).to_bytes(4,"big")+raw+rows
    return subprocess.check_output([HERE/"candidate"],input=line+root+data)


def diff(a):
    before,line = historical(a)
    root = line[:-1]
    new,raw = staged()
    old = files(Path.cwd().parent/"repo/.git/objects",root)
    union = sorted(old.keys() | new.keys())
    left,right = list(old.items()),list(new.items())
    result = bytearray()
    prev = b""
    i = j = 0
    for start in range(0,len(union),128):
        paths = union[start:start+128]
        end = paths[-1]
        k = bisect.bisect_right(left,end,lo=i,key=lambda pair:pair[0])
        m = bisect.bisect_right(right,end,lo=j,key=lambda pair:pair[0])
        rows = b"".join(row(p,old.get(p,b""),new.get(p,b"")) for p in paths)
        result.extend(batch(line,root,prev,left[i:k],right[j:m],b"".join(raw[j:m]),rows))
        i,j,prev = k,m,end
    if i!=len(left) or j!=len(right) or historical(a)!=(before,line) or staged()[1]!=raw:
        raise ValueError("changed or incomplete input")
    return result


if __name__=="__main__":
    if len(sys.argv)!=7 or sys.argv[1:6]!=["diff","--cached","--name-status","-z","--no-renames"]:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(diff(depth(sys.argv[6])))
    except (OSError,ValueError,zlib.error,subprocess.CalledProcessError):
        sys.exit(128)
