"""Create one child from the linked index without updating references."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from linkedhead.cli import resolve
from linkedwrite.cli import store, tree
from looseread.read import read
from commitwrite.write import write


def create(parent,message):
    message.decode("utf-8")
    head = resolve()
    objects = store()
    if len(message)>=10000 or head!=parent+b"\n" or read(objects,parent)[0]!=b"commit":
        raise ValueError("invalid message or parent")
    line = tree()+b"\n"
    if len(line)!=41 or read(objects,line[:40])[0]!=b"tree":
        raise ValueError("expected tree")
    body = subprocess.check_output([HERE/"candidate"],input=head+line+parent+message)
    if resolve()!=head or store()!=objects:
        raise ValueError("changed linked checkout")
    return write(objects,body)


if __name__=="__main__":
    if len(sys.argv)!=4 or sys.argv[2]!="-m":
        sys.exit(2)
    try:
        result = create(os.fsencode(sys.argv[1]),os.fsencode(sys.argv[3]))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(2)
    sys.stdout.buffer.write(result+b"\n")
