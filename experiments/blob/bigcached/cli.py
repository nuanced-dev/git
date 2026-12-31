"""Compare an attached first-parent tree with the staged index."""
import bisect
from pathlib import Path
import re
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from recursivetree.cli import snapshot
from recursivediff.cli import files, source, row, depth


def staged():
    data = subprocess.check_output([sys.executable,"-B",HERE.parent/"bigstage/cli.py","ls-files","-sz"])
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


def batch(prev,old,new,raw,rows):
    data = len(prev).to_bytes(2,"big")+prev+source(old)+source(new)+len(raw).to_bytes(4,"big")+raw+rows
    return subprocess.check_output([HERE/"candidate"],input=data)


def diff(directory,a):
    before = snapshot(directory)
    new,raw = staged()
    old = files(directory,a)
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
        result.extend(batch(prev,left[i:k],right[j:m],b"".join(raw[j:m]),rows))
        i,j,prev = k,m,end
    if i!=len(left) or j!=len(right) or snapshot(directory)!=before or staged()[1]!=raw:
        raise ValueError("changed or incomplete input")
    return result


if __name__=="__main__":
    if len(sys.argv)!=7 or sys.argv[1:6]!=["diff","--cached","--no-renames","--name-status","-z"]:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(diff(Path(".git"),depth(sys.argv[6])))
    except (OSError,ValueError,zlib.error,subprocess.CalledProcessError):
        sys.exit(128)
