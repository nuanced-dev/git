"""Publish a staged tree on a stable attached branch in a private test repo."""
from pathlib import Path
import os
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from directref.branch import kernel, regular
from refupdate.update import DIR, ZERO, update
from looseread.read import read, KINDS
from commitwrite.write import write
from directref.branch import commit


def observe(gitdir,name):
    fd = os.open(gitdir,DIR)
    try:
        head = regular(fd,b"HEAD",80)
        for component in (b"refs",b"heads"):
            child = os.open(component,DIR,dir_fd=fd)
            os.close(fd)
            fd = child
        try:
            current = regular(fd,name,41)
        except FileNotFoundError:
            current = None
        return head,current
    finally:
        os.close(fd)


def publish(name,message):
    gitdir = Path(".git")
    objects = gitdir/"objects"
    name = kernel(b"\2"+name)
    message.decode("utf-8")
    if len(message)>=10000:
        raise ValueError("message too long")
    head,current = observe(gitdir,name)
    if head!=b"ref: refs/heads/"+name+b"\n":
        raise ValueError("wrong branch")
    parent = b"" if current is None else commit(gitdir,current)
    tree = subprocess.run([sys.executable,"-B",HERE.parent/"largelevel/write.py","write-tree"],
                          stdout=subprocess.PIPE,check=True).stdout
    if len(tree)!=41 or read(objects,tree[:40])[0]!=b"tree":
        raise ValueError("expected tree")
    request = bytes([bool(parent)])+tree+parent+message
    body = subprocess.run([HERE.parent/"stagedcommit/candidate"],input=request,
                          stdout=subprocess.PIPE,check=True).stdout
    oid = write(objects,body)
    kind,stored = read(objects,oid)
    if stored!=body or observe(gitdir,name)!=(head,current):
        raise ValueError("changed object or ref")
    flags = bytes([bool(parent),current is not None,KINDS.index(kind),
                   len(head),len(name),len(current or b"")])
    proposed = oid+b"\n"
    packet = flags+proposed+tree+parent+head+name+(current or b"")+stored
    line = subprocess.run([HERE/"candidate"],input=packet,check=True,capture_output=True).stdout
    if line!=proposed:
        raise ValueError("unexpected ref line")
    update(gitdir,name,oid,parent or ZERO)
    return line


if __name__=="__main__":
    if len(sys.argv)!=4 or sys.argv[2]!="-m":
        sys.exit(2)
    try:
        line = publish(os.fsencode(sys.argv[1]),os.fsencode(sys.argv[3]))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(2)
    sys.stdout.buffer.write(line)
