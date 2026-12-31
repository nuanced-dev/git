"""Read literal first-parent HEAD paths in a stable private SHA-1 loose store."""
import hashlib
import re
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from branchtip.tip import observe
from directref.branch import regular
from largeblob.cli import blob
from looseread.read import kernel, load
from treepath.cli import resolve


def snapshot(directory):
    fd = os.open(directory,os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        head = regular(fd,b"HEAD",80)
    finally:
        os.close(fd)
    branch = head[16:-1]
    again,line = observe(directory,branch)
    if head!=again:
        raise ValueError("changed HEAD")
    return head,line,branch


def packet(objects,head,line,branch,depth=0):
    if not 0<=depth<32:
        raise ValueError("depth")
    tip = oid = line[:40]
    rows = []
    for step in range(depth+1):
        name = kernel(b"\0"+oid)
        raw = load(objects,name)
        digest = hashlib.sha1(raw).hexdigest().encode("ascii")
        body = raw[raw.index(0)+1:]
        size = len(raw).to_bytes(2,"big")
        rows.append(oid+len(body).to_bytes(2,"big")+body+name+digest+size+raw)
        if step<depth:
            if body[46:53]!=b"parent ":
                raise ValueError("missing parent")
            oid = body[53:93]
    prefix = bytes([len(head),len(branch)])+head+branch+line+bytes([depth])+tip
    return prefix+size+oid+name+digest+raw+b"".join(rows)


def lookup(directory,path,content,depth):
    objects = directory/"objects"
    before = snapshot(directory)
    tree = subprocess.run([HERE/"candidate"],input=packet(objects,*before,depth),
                          stdout=subprocess.PIPE,check=True).stdout
    folder,oid = resolve(objects,tree+b":"+path)
    if content and folder:
        raise ValueError("expected a blob")
    output = blob(objects,oid) if content else oid+b"\n"
    if snapshot(directory)!=before:
        raise ValueError("changed branch")
    return output


def main(args):
    if len(args)!=3 or args[:2] not in (["rev-parse","--verify"],["cat-file","blob"]):
        return 2
    request = os.fsencode(args[2])
    rev,sep,path = request.partition(b":")
    match = re.fullmatch(rb"HEAD(?:~([0-9]{1,2}))?",rev)
    if not sep or not match:
        return 128
    try:
        output = lookup(Path(".git"),path,args[0]=="cat-file",int(match[1] or b"0"))
    except (OSError,ValueError,zlib.error,subprocess.CalledProcessError):
        return 128
    sys.stdout.buffer.write(output)
    return 0


if __name__=="__main__":
    sys.exit(main(sys.argv[1:]))
