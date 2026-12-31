"""Porcelain v1 for one regular file tracked at HEAD and stage zero."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from ancestorpath.cli import snapshot, packet
from treepath.cli import resolve
from bigwork.cli import working, staged, blob


def status(path):
    directory = Path(".git")
    objects = directory/"objects"
    before = snapshot(directory)
    root = subprocess.check_output([HERE.parent/"ancestorpath/candidate"],
                                   input=packet(objects,*before))
    folder,head = resolve(objects,root+b":"+path)
    entries,rows = staged()
    if folder or path not in entries:
        raise ValueError("expected a tracked file")
    index = entries[path]
    a = blob(objects,index)
    present,b = working(path)
    data = bytes([present])+len(path).to_bytes(2,"big")+len(a).to_bytes(4,"big")
    result = subprocess.check_output([HERE/"candidate"],input=data+head+index+path+a+b)
    if staged()[1]!=rows or working(path)!=(present,b) or snapshot(directory)!=before:
        raise ValueError("changed observations")
    return result


if __name__=="__main__":
    flags = ["--literal-pathspecs","status","--porcelain=v1","-z","--untracked-files=no","--"]
    if sys.argv[1:-1]!=flags:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(status(os.fsencode(sys.argv[-1])))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
