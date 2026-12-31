"""Create one child from the linked index without updating references."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from linkedhead.cli import resolve, regular
from linkedadd.cli import destinations
from linkedwrite.cli import store
from linkededittree.cli import write as paired_tree
from looseread.read import read
from commitwrite.write import write


def packet(sym,branch,head,line,root,parent,message):
    return bytes([len(sym),len(branch)])+sym+branch+head+line+root+parent+message


def create(branch,parent,message):
    message.decode("utf-8")
    admin = destinations()
    sym = regular(admin/"HEAD",80)
    if sym!=b"ref: refs/heads/"+branch+b"\n":
        raise ValueError("wrong or detached branch")
    head = resolve()
    objects = store()
    if len(message)>=10000 or head!=parent+b"\n" or read(objects,parent)[0]!=b"commit":
        raise ValueError("invalid message or parent")
    line = paired_tree()
    kind,data = read(objects,line[:40])
    if len(line)!=41 or kind!=b"tree":
        raise ValueError("expected tree")
    root = hashlib.sha1(b"tree "+str(len(data)).encode()+b"\0"+data).hexdigest().encode()
    body = subprocess.check_output([HERE/"candidate"],input=packet(sym,branch,head,line,root,parent,message))
    if destinations()!=admin or regular(admin/"HEAD",80)!=sym or resolve()!=head or store()!=objects:
        raise ValueError("changed linked checkout")
    return write(objects,body)


if __name__=="__main__":
    if len(sys.argv)!=5 or sys.argv[3]!="-m":
        sys.exit(2)
    try:
        result = create(os.fsencode(sys.argv[1]),os.fsencode(sys.argv[2]),os.fsencode(sys.argv[4]))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(2)
    sys.stdout.buffer.write(result+b"\n")
