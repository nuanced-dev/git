"""Read literal HEAD paths in a stable private SHA-1 loose store."""
import hashlib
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


def packet(objects,head,line,branch):
    tip = line[:40]
    name = kernel(b"\0"+tip)
    raw = load(objects,name)
    digest = hashlib.sha1(raw).hexdigest().encode("ascii")
    return bytes([len(head),len(branch)])+head+branch+line+tip+name+digest+raw


def lookup(directory,path,content):
    objects = directory/"objects"
    before = snapshot(directory)
    tree = subprocess.run([HERE/"candidate"],input=packet(objects,*before),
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
    if not request.startswith(b"HEAD:"):
        return 128
    try:
        output = lookup(Path(".git"),request[5:],args[0]=="cat-file")
    except (OSError,ValueError,zlib.error,subprocess.CalledProcessError):
        return 128
    sys.stdout.buffer.write(output)
    return 0


if __name__=="__main__":
    sys.exit(main(sys.argv[1:]))
