"""Create one child from the linked index without updating references."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from linkedhead.cli import resolve
from linkedwrite.cli import store
from linkedpairtree.cli import write as paired_tree
from looseread.read import read
from commitwrite.write import write


def create(parent,message):
    message.decode("utf-8")
    head = resolve()
    objects = store()
    if len(message)>=10000 or head!=parent+b"\n" or read(objects,parent)[0]!=b"commit":
        raise ValueError("invalid message or parent")
    line = paired_tree()
    kind,data = read(objects,line[:40])
    if len(line)!=41 or kind!=b"tree":
        raise ValueError("expected tree")
    root = hashlib.sha1(b"tree "+str(len(data)).encode()+b"\0"+data).hexdigest().encode()
    body = subprocess.check_output([HERE/"candidate"],input=head+line+root+parent+message)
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
