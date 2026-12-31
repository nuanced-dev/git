"""Recursive name-status diff of two attached first-parent snapshots."""
import bisect
from pathlib import Path
import re
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from recursivetree.cli import listing, snapshot


def files(directory,depth):
    result = {}
    prev = b""
    for line in bytes(listing(directory,depth)).split(b"\0")[:-1]:
        path = line[53:]
        if not prev < path or len(path)>4094:
            raise ValueError("unsupported listing")
        result[path] = line[12:52]
        prev = path
    return result


def source(rows):
    return bytes([len(rows)])+b"".join(
        oid+len(p).to_bytes(2,"big")+p for p,oid in rows)


def row(p,a,b):
    code = 0 if a==b else 65 if not a else 68 if not b else 77
    return bytes([len(a),len(b),code])+len(p).to_bytes(2,"big")+a+b+p


def batch(prev,old,new,rows):
    data = len(prev).to_bytes(2,"big")+prev+source(old)+source(new)+rows
    return subprocess.check_output([HERE/"candidate"],input=data)


def diff(directory,a,b):
    before = snapshot(directory)
    old,new = files(directory,a),files(directory,b)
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
        result.extend(batch(prev,left[i:k],right[j:m],rows))
        i,j,prev = k,m,end
    if i!=len(left) or j!=len(right) or snapshot(directory)!=before:
        raise ValueError("changed or incomplete input")
    return result


def depth(arg):
    match = re.fullmatch(r"HEAD(?:~(0|[1-9][0-9]?))?",arg)
    if not match:
        raise ValueError("revision")
    return int(match[1] or 0)


if __name__=="__main__":
    if len(sys.argv)!=8 or sys.argv[1:6]!=["diff-tree","-r","--no-renames","--name-status","-z"]:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(diff(Path(".git"),depth(sys.argv[6]),depth(sys.argv[7])))
    except (OSError,ValueError,zlib.error,subprocess.CalledProcessError):
        sys.exit(128)
