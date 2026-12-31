"""List regular files in a stable private loose SHA-1 tree."""
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from ancestorpath.cli import packet, snapshot
from looseread.read import load


def listing(directory,depth):
    before = snapshot(directory)
    objects = directory/"objects"
    root = subprocess.check_output([HERE.parent/"ancestorpath/candidate"],
                                   input=packet(objects,*before,depth))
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

    with subprocess.Popen([HERE/"candidate"],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as child:
        walk(root,b"",1)
        child.stdin.close()
        if child.wait():
            raise ValueError("tree reader failed")
    if snapshot(directory)!=before:
        raise ValueError("changed branch")
    return output


if __name__=="__main__":
    if len(sys.argv)!=4 or sys.argv[1:3]!=["ls-tree","-rz"]:
        sys.exit(2)
    match = re.fullmatch(r"HEAD(?:~(0|[1-9][0-9]?))?",sys.argv[3])
    if not match:
        sys.exit(128)
    try:
        sys.stdout.buffer.write(listing(Path(".git"),int(match[1] or "0")))
    except (OSError,ValueError,zlib.error,subprocess.CalledProcessError):
        sys.exit(128)
