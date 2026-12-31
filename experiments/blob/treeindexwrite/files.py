"""Write a complete synthetic index to stdout after checking the tree."""
import hashlib
from pathlib import Path
import subprocess
import sys
import zlib

from treedirs.dirs import fetch, packet, pair, projection


def pairs(files):
    return bytes([len(files)])+b"".join(pair(p,o) for p,o in files)


def prepare(root, oid):
    prefix, frame, _, rows = fetch(root, oid)
    dirs, records, files = [], [], []
    for directory, p, o in rows:
        if directory:
            dirs.append((p,o))
            header, data, _, children = fetch(root,o)
            records.append(bytes([len(p)])+len(data).to_bytes(2,"big")+header[40:]
                           +p+data+packet(children))
            files.extend((p+b"/"+n,v) for _,n,v in children)
        else:
            files.append((p,o))
        if len(files)>128:
            raise ValueError("too many files")
    start = prefix+projection(rows,dirs,b"")+bytes([len(records)])+b"".join(records)
    return start, files, frame


def staged(files):
    return bytes([len(files)])+b"".join(pair(p,bytes.fromhex(o.decode())) for p,o in files)


def serialize(root, oid):
    start, files, frame = prepare(root, oid)
    packet = start+pairs(files)+staged(files)+frame

    def encode(checksum):
        return subprocess.run([Path(__file__).with_name("candidate")],input=checksum+packet,
                              capture_output=True,check=True).stdout

    draft = encode(bytes(20))
    checksum = hashlib.sha1(draft[:-20]).digest()
    final = encode(checksum)
    if len(draft) < 32 or final != draft[:-20]+checksum:
        raise ValueError("inconsistent index")
    return final


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(serialize(sys.argv[1], sys.argv[2].encode()))
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
