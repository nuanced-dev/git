"""List immediate directories after checking the root and every directory link."""
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import zlib

from looseread.read import load

BASE = Path(__file__).resolve().parents[1]


def check(package, data):
    subprocess.run([BASE/package/"candidate"], input=data, stdout=subprocess.PIPE, check=True)


def fetch(root, oid):
    if not re.fullmatch(b"[a-f0-9]{40}", oid):
        raise ValueError("expected full lowercase ID")
    name = oid[:2]+b"/"+oid[2:]
    frame = load(root, name)
    digest = hashlib.sha1(frame).hexdigest().encode()
    body = frame[frame.index(0)+1:]
    rows = []
    i = 0
    while i < len(body):
        j = body.index(0, i)
        mode, key = body[i:j].split(b" ", 1)
        if len(rows) >= 128 or j+21 > len(body) or mode not in (b"40000", b"100644"):
            raise ValueError("unsupported tree")
        rows.append((mode == b"40000", key, body[j+1:j+21].hex().encode()))
        i = j+21
    return oid+name+digest, frame, body, rows


def pair(key, oid):
    return oid+len(key).to_bytes(2,"big")+key


def packet(rows):
    return bytes([len(rows)])+b"".join(bytes([d])+pair(p,o) for d,p,o in rows)


def projection(rows, dirs, body):
    return packet(rows)+bytes([len(dirs)])+b"".join(pair(p,o) for p,o in dirs)+body


def listing(root, oid):
    prefix, frame, body, rows = fetch(root, oid)
    check("subtreecheck", prefix+packet(rows)+frame)
    dirs = [(p,o) for d,p,o in rows if d]
    check("treedirs", projection(rows, dirs, body))
    for key, child in dirs:
        header, data, _, children = fetch(root, child)
        check("treeedge", header+bytes([len(key)])+len(body).to_bytes(2,"big")
              +key+body+packet(rows)+packet(children)+data)
    return b"".join(b"040000 tree "+o+b"\t"+p+b"\0" for p,o in dirs)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(listing(sys.argv[1], sys.argv[2].encode()))
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
