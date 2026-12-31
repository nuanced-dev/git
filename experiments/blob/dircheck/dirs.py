"""Gather immediate subtrees and submit one complete batch for verification."""
import subprocess
import sys
import zlib

from treedirs.dirs import check, fetch, packet, projection


def witness(root, key, oid):
    header, frame, _, rows = fetch(root, oid)
    return (bytes([len(key)])+len(frame).to_bytes(2,"big")+header[40:]
            +key+frame+packet(rows))


def batch(rows, dirs, body, records):
    return projection(rows,dirs,b"")+bytes([len(records)])+b"".join(records)+body


def listing(root, oid):
    prefix, frame, body, rows = fetch(root, oid)
    check("subtreecheck", prefix+packet(rows)+frame)
    dirs = [(p,o) for d,p,o in rows if d]
    records = [witness(root,p,o) for p,o in dirs]
    check("dircheck", batch(rows,dirs,body,records))
    return b"".join(b"040000 tree "+o+b"\t"+p+b"\0" for p,o in dirs)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(listing(sys.argv[1], sys.argv[2].encode()))
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
