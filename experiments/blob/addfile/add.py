"""Stage a single literal raw file in a private, stable test repository."""
import hashlib
import os
from pathlib import Path
import stat
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from indexinstall.install import read_index
from indexupdate.update import update
from loosewrite.write import write

DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def kernel(packet):
    return subprocess.run([HERE/"candidate"],input=packet,check=True,
                          stdout=subprocess.PIPE).stdout


def read_file(root, path):
    kernel(b"\0"+path)
    parts = path.split(b"/")
    parent = os.open(root, DIR)
    try:
        for part in parts[:-1]:
            child = os.open(part, DIR, dir_fd=parent)
            os.close(parent)
            parent = child
            try:
                os.stat(b".git", dir_fd=parent, follow_symlinks=False)
            except FileNotFoundError:
                continue
            raise ValueError("nested repository")
        flags = os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW
        fd = os.open(parts[-1],flags,dir_fd=parent)
        with os.fdopen(fd,"rb") as f:
            before = os.fstat(fd)
            if not stat.S_ISREG(before.st_mode):
                raise ValueError("not a regular file")
            mode = 0o100755 if before.st_mode & 0o111 else 0o100644
            body = f.read(10000)
            after = os.fstat(fd)
            if (before.st_size != len(body) or before.st_mtime_ns != after.st_mtime_ns
                    or before.st_ctime_ns != after.st_ctime_ns):
                raise ValueError("oversized or changing file")
    finally:
        os.close(parent)
    frame = kernel(b"\1"+mode.to_bytes(4,"big")+len(path).to_bytes(2,"big")+path+body)
    return body,hashlib.sha1(frame).digest()


def add(root, path):
    gitdir = Path(root)/".git"
    directory = os.open(gitdir, DIR)
    try:
        expected = read_index(directory)
    finally:
        os.close(directory)
    body,oid = read_file(root,path)
    if write(gitdir/"objects",body) != oid.hex().encode():
        raise ValueError("inconsistent blob ID")
    return update(gitdir,expected,oid,path)


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1:3] != ["add","--"]:
        sys.exit(2)
    try:
        add(".",os.fsencode(sys.argv[3]))
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
