"""Compare one literal tracked regular file against the staged blob."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from bigadd.cli import read_file
from bigcached.cli import staged
from largeblob.cli import blob


def working(path):
    try:
        return True,read_file(".",path)[0]
    except FileNotFoundError:
        if os.path.lexists(path):
            raise
        return False,b""


def diff(path):
    entries,rows = staged()
    if path not in entries:
        raise ValueError("expected tracked file")
    a = blob(Path(".git/objects"),entries[path])
    present,b = working(path)
    packet = bytes([present])+len(path).to_bytes(2,"big")+len(a).to_bytes(4,"big")+path+a+b
    result = subprocess.check_output([HERE/"candidate"],input=packet)
    if staged()[1]!=rows or working(path)!=(present,b):
        raise ValueError("changed inputs")
    return result


if __name__=="__main__":
    if len(sys.argv)!=7 or sys.argv[1:6]!=["--literal-pathspecs","diff","--name-status","-z","--"]:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(diff(os.fsencode(sys.argv[6])))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
