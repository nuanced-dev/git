"""Propose a raw modification report for an explicit pair of commits."""
import subprocess
import sys
import zlib

from commitsources.files import source, snapshot
from treedirs.dirs import check


def revision(root, oid):
    header, tree = source(root, oid)
    data, sources = snapshot(root, tree)
    return header, data, sources


def part(header, data):
    return (len(header)+len(data)).to_bytes(4, "big")+header+data


def review(root, left, right):
    a, x, old = revision(root, left)
    b, y, new = revision(root, right)
    report = b"".join(b"M\0"+p+b"\0" for (p,v,*_),(_,w,*_) in zip(old,new) if v != w)
    check("commitreview", part(a,x)+part(b,y)+report)
    return report


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(review(sys.argv[1],sys.argv[2].encode(),sys.argv[3].encode()))
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
