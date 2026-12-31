"""Read one committed regular file in the private sibling layout."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from linkedtree.cli import root
from treepath.cli import resolve
from largeblob.cli import blob


def show(path):
    if not 1<=len(path)<=4096:
        raise ValueError("invalid path length")
    line = root()
    packet = line+len(path).to_bytes(2,"big")+path+line[:-1]+b":"+path
    request = subprocess.check_output([here/"candidate"],input=packet)
    objects = Path.cwd().parent/"repo/.git/objects"
    directory,oid = resolve(objects,request)
    if directory:
        raise ValueError("expected a file")
    return blob(objects,oid)


if __name__=="__main__":
    if len(sys.argv)!=3 or sys.argv[1]!="show" or not sys.argv[2].startswith("HEAD:"):
        sys.exit(2)
    try:
        sys.stdout.buffer.write(show(os.fsencode(sys.argv[2][5:])))
    except (ValueError,OSError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
