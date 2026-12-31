"""Read a literal file at a bounded linked first-parent revision."""
import os
from pathlib import Path
import re
import subprocess
import sys
import zlib

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from linkedhead.cli import resolve as head
from linkedancestor.cli import packet
from treepath.cli import resolve
from largeblob.cli import blob


def show(depth,path):
    if not 1<=len(path)<=4096:
        raise ValueError("path length")
    objects = Path.cwd().parent/"repo/.git/objects"
    before = head()
    chain = packet(objects,before,depth)
    chosen = subprocess.check_output([here.parent/"linkedancestor/candidate"],input=chain)
    line = subprocess.check_output([here/"candidate"],input=chosen+chain)
    data = line+len(path).to_bytes(2,"big")+path+line[:-1]+b":"+path
    request = subprocess.check_output([here.parent/"linkedpath/candidate"],input=data)
    directory,oid = resolve(objects,request)
    if directory:
        raise ValueError("expected a file")
    body = blob(objects,oid)
    if head()!=before:
        raise ValueError("changed HEAD")
    return body


if __name__=="__main__":
    if len(sys.argv)!=3 or sys.argv[1]!="show":
        sys.exit(2)
    rev,_,path = os.fsencode(sys.argv[2]).partition(b":")
    match = re.fullmatch(rb"HEAD~([0-9]{1,2})",rev)
    if not match:
        sys.exit(128)
    try:
        sys.stdout.buffer.write(show(int(match[1]),path))
    except (ValueError,OSError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
