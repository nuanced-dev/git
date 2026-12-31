"""Compare a literal tracked index entry to a linked first-parent revision."""
import os
from pathlib import Path
import re
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from linkedpast.cli import root
from linkedstage.cli import listing
from treepath.cli import resolve


def diff(depth,path):
    if not 1<=len(path)<=4094 or any(p in (b"",b".",b"..",b".git") for p in path.split(b"/")):
        raise ValueError("invalid path")
    initial,line = root(depth)
    request = line[:-1]+b":"+path
    rows = listing()
    matches = [r for r in rows.split(b"\0") if r[50:]==path]
    if len(matches)!=1:
        raise ValueError("missing or ambiguous stage row")
    row = matches[0]+b"\0"
    folder,old = resolve(Path.cwd().parent/"repo/.git/objects",request)
    if folder:
        raise ValueError("expected file")
    data = line+row[7:47]+len(path).to_bytes(2,"big")+old+path+request+row
    output = subprocess.check_output([HERE/"candidate"],input=data)
    if listing()!=rows or root(depth)!=(initial,line):
        raise ValueError("changed observations")
    return output


if __name__=="__main__":
    flags = ["--literal-pathspecs","diff","--cached","--name-status","-z","--no-renames"]
    if len(sys.argv)!=10 or sys.argv[1:7]!=flags or sys.argv[8]!="--":
        sys.exit(2)
    match = re.fullmatch(r"HEAD~([0-9]{1,2})",sys.argv[7])
    if not match:
        sys.exit(128)
    try:
        sys.stdout.buffer.write(diff(int(match[1]),os.fsencode(sys.argv[9])))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
