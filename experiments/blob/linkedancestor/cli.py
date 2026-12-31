"""Bounded first-parent lookup in a stable private linked checkout."""
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from linkedhead.cli import resolve
from looseread.read import kernel, load


def packet(objects,line,depth):
    if not 0 <= depth < 32:
        raise ValueError("depth")
    tip = oid = line[:40]
    rows = []
    for step in range(depth+1):
        name = kernel(b"\0"+oid)
        raw = load(objects,name)
        digest = hashlib.sha1(raw).hexdigest().encode("ascii")
        body = raw[raw.index(0)+1:]
        rows.append(oid+len(body).to_bytes(2,"big")+body+name+digest+len(raw).to_bytes(2,"big")+raw)
        if step < depth:
            if body[46:53]!=b"parent ":
                raise ValueError("missing parent")
            oid = body[53:93]
    return bytes([depth])+line+tip+b"".join(rows)


def lookup(depth):
    line = resolve()
    data = packet(Path.cwd().parent/"repo/.git/objects",line,depth)
    output = subprocess.check_output([HERE/"candidate"],input=data)
    if resolve()!=line:
        raise ValueError("changed HEAD")
    return output


if __name__=="__main__":
    if len(sys.argv)!=4 or sys.argv[1:3]!=["rev-parse","--verify"]:
        sys.exit(2)
    match = re.fullmatch(r"HEAD~([0-9]{1,2})",sys.argv[3])
    if not match:
        sys.exit(128)
    try:
        sys.stdout.buffer.write(lookup(int(match[1])))
    except (OSError,ValueError,zlib.error,subprocess.CalledProcessError):
        sys.exit(128)
