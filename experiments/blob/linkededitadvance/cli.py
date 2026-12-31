"""Advance one attached branch in a private linked checkout without reflogs."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from linkedadd.cli import destinations
from linkedstage.cli import regular
from linkedhead.cli import resolve
from linkedwrite.cli import store
from linkededitcommit.cli import packet as child_packet
from linkededittree.cli import write as paired_tree
from looseread.read import read, KINDS
from commitwrite.write import write
from refupdate.update import update


def advance(branch,parent,message):
    message.decode("utf-8")
    admin = destinations()
    objects = store()
    base = objects.parent
    head = regular(admin/"HEAD",80)
    resolved = resolve()
    if head!=b"ref: refs/heads/"+branch+b"\n" or resolved!=parent+b"\n":
        raise ValueError("wrong branch or parent")
    if len(message)>=10000 or read(objects,parent)[0]!=b"commit":
        raise ValueError("invalid message or parent")
    ref = base/"refs/heads"/branch.decode("ascii")
    if any(os.path.lexists(p) for p in (ref.with_suffix(".lock"),base/"packed-refs",base/"logs",admin/"logs")):
        raise ValueError("locked or unsupported layout")
    line = paired_tree()
    kind,data = read(objects,line[:40])
    if len(line)!=41 or kind!=b"tree":
        raise ValueError("expected tree")
    root = hashlib.sha1(b"tree "+str(len(data)).encode()+b"\0"+data).hexdigest().encode()
    body = subprocess.check_output([HERE.parent/"linkededitcommit/candidate"],input=child_packet(head,branch,resolved,line,root,parent,message))
    oid = write(objects,body)
    kind,stored = read(objects,oid)
    current = regular(ref,41)
    proposed = oid+b"\n"
    observed = regular(admin/"HEAD",80)
    flags = bytes([len(observed),len(branch),KINDS.index(kind)])+len(body).to_bytes(2,"big")
    packet = bytes([len(head)])+head+root+resolved+flags+parent+current+proposed+line+observed+branch+body+stored
    if subprocess.check_output([HERE/"candidate"],input=packet)!=proposed:
        raise ValueError("unexpected revision")
    if store()!=objects or destinations()!=admin or regular(admin/"HEAD",80)!=head or resolve()!=resolved:
        raise ValueError("changed checkout")
    update(base,branch,oid,parent)
    return oid


if __name__=="__main__":
    if len(sys.argv)!=5 or sys.argv[3]!="-m":
        sys.exit(2)
    try:
        result = advance(os.fsencode(sys.argv[1]),os.fsencode(sys.argv[2]),os.fsencode(sys.argv[4]))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(2)
    sys.stdout.buffer.write(result+b"\n")
