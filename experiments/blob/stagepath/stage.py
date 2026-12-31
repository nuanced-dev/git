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


from addfile.add import kernel
from indexinstall.install import install
from indexupdate.update import snapshot


def worktree(root, path):
    parts = path.split(b"/")
    if any(p.lower() in (b"", b".", b"..", b".git") for p in parts):
        raise ValueError("unsafe path")
    parent = os.open(root, DIR)
    try:
        for part in parts[:-1]:
            try:
                child = os.open(part, DIR, dir_fd=parent)
            except FileNotFoundError:
                return None
            os.close(parent)
            parent = child
            try:
                os.stat(b".git", dir_fd=parent, follow_symlinks=False)
            except FileNotFoundError:
                continue
            raise ValueError("nested repository")
        try:
            fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        except FileNotFoundError:
            return None
        with os.fdopen(fd, "rb") as stream:
            before = os.fstat(fd)
            if not stat.S_ISREG(before.st_mode) or before.st_mode & 0o111:
                raise ValueError("unsupported mode")
            data = stream.read(10000)
            after = os.fstat(fd)
            if (before.st_size != len(data) or before.st_mtime_ns != after.st_mtime_ns
                    or before.st_ctime_ns != after.st_ctime_ns):
                raise ValueError("oversized or changing file")
            return data
    finally:
        os.close(parent)


def add(root, path):
    gitdir = Path(root)/".git"
    directory = os.open(gitdir, DIR)
    try:
        expected = read_index(directory)
    finally:
        os.close(directory)
    kernel(b"\0"+path)
    body = worktree(root,path)
    if body is None:
        packet = len(path).to_bytes(2,"big")+path+snapshot(expected)
        kept = subprocess.run([HERE/"candidate"],input=packet,check=True,
                              stdout=subprocess.PIPE).stdout
        return install(gitdir,expected,kept)
    frame = kernel(b"\1"+(0o100644).to_bytes(4,"big")+len(path).to_bytes(2,"big")+path+body)
    oid = hashlib.sha1(frame).digest()
    if write(gitdir/"objects",body) != oid.hex().encode():
        raise ValueError("inconsistent blob ID")
    return update(gitdir,expected,oid,path)


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1:3] != ["add","--"]:
        sys.exit(2)
    try:
        add(".",os.fsencode(sys.argv[3]))
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(128)
