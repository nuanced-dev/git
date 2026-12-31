"""Read a stage-zero blob from a private sibling worktree."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from linkedstage.cli import listing
from largeblob.cli import blob


def check(path,oid,row):
    packet = len(path).to_bytes(2,"big")+oid+path+row
    subprocess.run([HERE/"candidate"],input=packet,check=True)


def show(path):
    if not 1<=len(path)<=4094 or b":" in path or any(
            part in (b"",b".",b"..") for part in path.split(b"/")):
        raise ValueError("expected a literal index path")
    rows = listing()
    matches = [row for row in rows.split(b"\0") if row[50:]==path]
    if len(matches)!=1:
        raise ValueError("expected one stage-zero entry")
    row = matches[0]
    oid = row[7:47]
    check(path,oid,row+b"\0")
    body = blob(Path.cwd().parent/"repo/.git/objects",oid)
    if listing()!=rows:
        raise ValueError("changed index")
    return body


if __name__=="__main__":
    if len(sys.argv)!=3 or sys.argv[1]!="show" or not sys.argv[2].startswith(":"):
        sys.exit(2)
    try:
        sys.stdout.buffer.write(show(os.fsencode(sys.argv[2][1:])))
    except (ValueError,OSError,zlib.error,subprocess.CalledProcessError):
        sys.exit(128)
