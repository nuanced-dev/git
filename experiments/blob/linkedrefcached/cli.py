"""Compare a linked shared branch tree with the staged index."""
import bisect
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from linkedcached.cli import files, staged
from linkedreftree.cli import resolve
from recursivediff.cli import source, row


def fields(request,name):
    return len(request).to_bytes(2,"big")+request+len(name).to_bytes(2,"big")+name


def batch(header,line,root,prev,old,new,raw,rows):
    data = len(prev).to_bytes(2,"big")+prev+source(old)+source(new)+len(raw).to_bytes(4,"big")+raw+rows
    return subprocess.check_output([HERE/"candidate"],input=header+line+root+data)


def diff(a):
    line = resolve(a)
    header = fields(a,a[11:])
    root = line[:-1]
    new,raw = staged()
    old = files(Path.cwd().parent/"repo/.git/objects",root)
    union = sorted(old.keys() | new.keys())
    left,right = list(old.items()),list(new.items())
    result = bytearray()
    prev = b""
    i = j = 0
    if not union:
        result.extend(batch(header,line,root,prev,[],[],b"",b""))
    for start in range(0,len(union),128):
        paths = union[start:start+128]
        end = paths[-1]
        k = bisect.bisect_right(left,end,lo=i,key=lambda pair:pair[0])
        m = bisect.bisect_right(right,end,lo=j,key=lambda pair:pair[0])
        rows = b"".join(row(p,old.get(p,b""),new.get(p,b"")) for p in paths)
        result.extend(batch(header,line,root,prev,left[i:k],right[j:m],b"".join(raw[j:m]),rows))
        i,j,prev = k,m,end
    if i!=len(left) or j!=len(right) or resolve(a)!=line or staged()[1]!=raw:
        raise ValueError("changed or incomplete input")
    return result


if __name__=="__main__":
    if len(sys.argv)!=7 or sys.argv[1:6]!=["diff","--cached","--name-status","-z","--no-renames"]:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(diff(os.fsencode(sys.argv[6])))
    except (OSError,ValueError,zlib.error,subprocess.CalledProcessError):
        sys.exit(128)
