"""Tracked-only status in stable standalone SHA-1 files repositories."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0,str(BASE))
from directref.branch import regular
from pathstatus.status import column
from workdiff.diff import diff
from repostatus.status import FLAGS, report

DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def kernel(package, data):
    return subprocess.run([BASE/package/"candidate"],input=data,check=True,stdout=subprocess.PIPE).stdout


def exists(parent, name):
    try:
        os.stat(name,dir_fd=parent,follow_symlinks=False)
    except FileNotFoundError:
        return False
    return True


def observe(directory):
    fd = os.open(directory,DIR)
    try:
        if any(exists(fd,n) for n in ("packed-refs","commondir","reftable")):
            raise ValueError("unsupported reference store")
        os.close(os.open("objects",DIR,dir_fd=fd))
        index = exists(fd,"index")
        head = regular(fd,"HEAD",80)
        target = kernel("headref",head)
        line = None
        if target[:1] == b"\1":
            for part in ("refs","heads"):
                child = os.open(part,DIR,dir_fd=fd)
                os.close(fd)
                fd = child
            if exists(fd,target[1:]):
                line = regular(fd,target[1:],41)
    finally:
        os.close(fd)
    packet = bytes([line is not None,len(head)])+head+(line or b"")
    return kernel("unborn",packet),index


def status(root):
    directory = Path(root)/".git"
    state,index = observe(directory)
    if state in (b"\2",b"\3"):
        return report(root)
    if state != b"\1":
        raise ValueError("invalid HEAD state")
    packet = bytearray()
    if index:
        names = subprocess.run([sys.executable,BASE/"listfiles/cli.py","--git-dir",directory,
                                "ls-files","-z"],check=True,stdout=subprocess.PIPE).stdout
        for path in names.split(b"\0")[:-1]:
            y = column(diff(root,path),path)
            packet.extend(b"A"+y+len(path).to_bytes(2,"big")+path)
    return kernel("repostatus",packet)


if __name__ == "__main__":
    if sys.argv[1:] != FLAGS:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(status("."))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(2)
