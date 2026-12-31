"""Propose a diff for two explicit loose tree IDs. Only the checker emits rows."""
from pathlib import Path
import subprocess
import sys
import zlib

from twolevel.files import prepare, pairs

KERNEL = Path(__file__).resolve().with_name("candidate")


def packet(snapshot):
    prefix, files, frame = snapshot
    data = prefix+pairs(files)+frame
    return len(data).to_bytes(4,"big")+data


def proposal(old, new):
    a,b = dict(old),dict(new)
    rows = []
    for p in sorted(a.keys()|b.keys()):
        x,y = a.get(p,b""),b.get(p,b"")
        code = 0 if x==y else 65 if not x else 68 if not y else 77
        rows.append(bytes([len(x),len(y),code])+len(p).to_bytes(2,"big")+x+y+p)
    return b"".join(rows)


def diff(root, before, after):
    a = prepare(root,before)
    b = prepare(root,after)
    data = packet(a)+packet(b)+proposal(a[1],b[1])
    return subprocess.run([KERNEL],input=data,stdout=subprocess.PIPE,check=True).stdout


if __name__ == "__main__":
    if len(sys.argv)!=4:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(diff(sys.argv[1],sys.argv[2].encode(),sys.argv[3].encode()))
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
