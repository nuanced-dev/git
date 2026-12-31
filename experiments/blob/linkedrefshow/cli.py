"""Read one committed regular file in the private sibling layout."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from linkedreftree.cli import resolve as root
from linkedattach.cli import packet
from treepath.cli import resolve
from wideblob.cli import blob


def show(arg):
    branch,sep,path = arg.partition(b":")
    if not sep or not 1<=len(path)<=4096:
        raise ValueError("expected a branch and literal path")
    line = root(branch)
    data = packet((arg,branch,path,line),line[:-1]+b":"+path)
    request = subprocess.check_output([here/"candidate"],input=data)
    objects = Path.cwd().parent/"repo/.git/objects"
    directory,oid = resolve(objects,request)
    if directory:
        raise ValueError("expected a file")
    body = blob(objects,oid)
    if root(branch)!=line:
        raise ValueError("changed tree")
    return body


if __name__=="__main__":
    if len(sys.argv)!=3 or sys.argv[1]!="show":
        sys.exit(2)
    try:
        sys.stdout.buffer.write(show(os.fsencode(sys.argv[2])))
    except (ValueError,OSError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
