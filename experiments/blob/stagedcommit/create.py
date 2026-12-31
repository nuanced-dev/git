"""Create a root or single-parent commit from a private staged snapshot. No ref update."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from looseread.read import read
from commitwrite.write import write


def create(args):
    if len(args) not in (2,4) or args[-2] != b"-m" or (len(args)==4 and args[0]!=b"-p"):
        raise ValueError("expected [-p PARENT] -m MESSAGE")
    message = args[-1]
    message.decode("utf-8")
    if len(message)>=10000:
        raise ValueError("message too long")
    objects = Path(".git/objects")
    parent = b""
    if len(args)==4:
        parent = args[1]
        if len(parent)!=40 or read(objects,parent)[0]!=b"commit":
            raise ValueError("expected commit parent")
    line = subprocess.run([sys.executable,"-B",HERE.parent/"largelevel/write.py","write-tree"],
                          stdout=subprocess.PIPE,check=True).stdout
    if len(line)!=41 or read(objects,line[:40])[0]!=b"tree":
        raise ValueError("expected tree")
    packet = bytes([int(bool(parent))])+line+parent+message
    body = subprocess.run([HERE/"candidate"],input=packet,check=True,stdout=subprocess.PIPE).stdout
    return write(objects,body)


if __name__=="__main__":
    try:
        result = create([os.fsencode(x) for x in sys.argv[1:]])
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(2)
    sys.stdout.buffer.write(result+b"\n")
