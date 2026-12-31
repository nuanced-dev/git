"""Advance one attached branch in a private linked checkout without reflogs."""
import os, hashlib
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from linkedadd.cli import destinations
from linkedstage.cli import regular
from linkedhead.cli import resolve
from linkedwrite.cli import store, tree
from looseread.read import read, KINDS, kernel, load
from commitwrite.write import write
from refupdate.update import update


def advance(branch,parent,message,initial):
    if message!=b"Stage the linked decoder" or len(initial)!=40:
        raise ValueError("expected the fixed message and initial tree")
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
    line = tree()+b"\n"
    if len(line)!=41 or read(objects,line[:40])[0]!=b"tree":
        raise ValueError("expected tree")
    body = subprocess.check_output([HERE.parent/"linkedcommit/candidate"],input=resolved+line+parent+message)
    name = kernel(b"\0"+parent)
    raw = load(objects,name)
    digest = hashlib.sha1(raw).hexdigest().encode()
    packet = resolved+name+digest+initial+b"\n"+line+parent+raw
    if subprocess.check_output([HERE/"candidate"],input=packet)!=body:
        raise ValueError("child body mismatch")
    oid = write(objects,body)
    kind,stored = read(objects,oid)
    current = regular(ref,41)
    proposed = oid+b"\n"
    flags = bytes([len(head),len(branch),KINDS.index(kind)])+len(body).to_bytes(2,"big")
    packet = resolved+flags+parent+current+proposed+line+head+branch+body+stored
    if subprocess.check_output([HERE.parent/"linkedadvance/candidate"],input=packet)!=proposed:
        raise ValueError("unexpected revision")
    if store()!=objects or destinations()!=admin or regular(admin/"HEAD",80)!=head or resolve()!=resolved:
        raise ValueError("changed checkout")
    update(base,branch,oid,parent)
    return oid


if __name__=="__main__":
    if len(sys.argv)!=6 or sys.argv[3]!="-m":
        sys.exit(2)
    try:
        result = advance(os.fsencode(sys.argv[1]),os.fsencode(sys.argv[2]),os.fsencode(sys.argv[4]),os.fsencode(sys.argv[5]))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(2)
    sys.stdout.buffer.write(result+b"\n")
