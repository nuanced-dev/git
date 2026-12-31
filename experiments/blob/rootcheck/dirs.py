"""Gather immediate subtrees and submit one complete batch for verification."""
import subprocess
import sys
import zlib

from treedirs.dirs import check, fetch
from dircheck.dirs import batch, witness


def prepare(root, oid):
    prefix, frame, _, rows = fetch(root, oid)
    dirs = [(p,o) for d,p,o in rows if d]
    records = [witness(root,p,o) for p,o in dirs]
    return prefix+batch(rows,dirs,frame,records), dirs


def listing(root, oid):
    data, dirs = prepare(root, oid)
    check("rootcheck", data)
    return b"".join(b"040000 tree "+o+b"\t"+p+b"\0" for p,o in dirs)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(listing(sys.argv[1], sys.argv[2].encode()))
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
