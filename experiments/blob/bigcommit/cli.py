"""Write one child of an attached branch without moving a ref."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from looseread.read import read
from commitwrite.write import write
from branchtip.tip import check, observe


def create(args):
    if len(args)!=4 or args[2]!=b"-m":
        raise ValueError("expected BRANCH PARENT -m MESSAGE")
    branch,parent,_,message = args
    message.decode("utf-8")
    if len(message)>=10000:
        raise ValueError("message too long")
    directory = Path(".git")
    objects = directory/"objects"
    check(directory,branch,parent)
    head,ref = observe(directory,branch)
    if read(objects,parent)[0]!=b"commit":
        raise ValueError("expected commit parent")
    line = subprocess.check_output([sys.executable,"-B",HERE.parent/"presenttree/cli.py","write-tree"])
    if len(line)!=41 or read(objects,line[:40])[0]!=b"tree":
        raise ValueError("expected tree")
    packet = bytes([len(head),len(branch)])+head+branch+ref+line+parent+message
    body = subprocess.check_output([HERE/"candidate"],input=packet)
    if observe(directory,branch)!=(head,ref):
        raise ValueError("branch changed")
    return write(objects,body)


if __name__=="__main__":
    try:
        result = create([os.fsencode(x) for x in sys.argv[1:]])
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(2)
    sys.stdout.buffer.write(result+b"\n")
