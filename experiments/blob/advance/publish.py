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
from selfsnapshot.run import command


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


def publish(gitdir,name,parent,oid,tree):
    name = kernel(b"\2"+name)
    if len(parent) not in (0,40) or parent == ZERO or len(oid) != 40 or len(tree) != 40:
        raise ValueError("invalid request")
    kind,body = read(gitdir/"objects",oid)
    head,current = observe(gitdir,name)
    flags = bytes([bool(parent),current is not None,KINDS.index(kind),
                   len(head),len(name),len(current or b"")])
    packet = flags+oid+tree+parent+head+name+(current or b"")+body
    line = subprocess.run([HERE/"candidate"],input=packet,check=True,capture_output=True).stdout
    if line != oid+b"\n":
        raise ValueError("unexpected ref line")
    update(gitdir,name,oid,parent or ZERO)


def advance(name,parent,message):
    tree = command("nestedtree/nested.py","write-tree")
    args = ["-p",parent] if parent else []
    oid = command("makecommit/create.py","commit-tree",tree,*args,"-m",message)
    publish(Path(".git"),name,parent,oid,tree)
    return oid


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(2)
    try:
        result = advance(os.fsencode(sys.argv[1]),os.fsencode(sys.argv[2]),sys.argv[3])
    except (ValueError,OSError,subprocess.CalledProcessError,zlib.error):
        sys.exit(2)
    sys.stdout.buffer.write(result+b"\n")
