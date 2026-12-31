"""Read a private, stable checkout-index export alongside its installed index."""
import os
from pathlib import Path
import stat
import subprocess
import sys
import zlib

from indexreceipt.files import collect, fields, observe, observed

DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def manifest(root):
    rows = []

    def walk(fd, prefix, depth):
        with os.scandir(fd) as entries:
            for entry in entries:
                name = os.fsencode(entry.name)
                path = prefix+name
                if depth == 0 and entry.is_dir(follow_symlinks=False):
                    child = os.open(name, DIR, dir_fd=fd)
                    try:
                        walk(child,path+b"/",1)
                    finally:
                        os.close(child)
                    continue
                if not entry.is_file(follow_symlinks=False) or len(rows) >= 128:
                    raise ValueError("unsupported export")
                file = os.open(name,os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW,dir_fd=fd)
                with os.fdopen(file,"rb") as stream:
                    if not stat.S_ISREG(os.fstat(file).st_mode):
                        raise ValueError("expected regular file")
                    body = stream.read(10000)
                if len(body) >= 10000:
                    raise ValueError("oversized file")
                rows.append((path,body))

    try:
        fd = os.open(root,DIR)
    except FileNotFoundError:
        return []
    try:
        walk(fd,b"out/",0)
    finally:
        os.close(fd)
    return sorted(rows)


def packet(rows):
    return bytes([len(rows)])+b"".join(fields(p,b) for p,b in rows)


def verify(gitdir, branch, oid):
    root = Path(gitdir).parent/"out"
    data,refs,installed = collect(gitdir,branch,oid)
    rows = manifest(root)
    subprocess.run([Path(__file__).with_name("candidate")],input=packet(rows)+data,check=True)
    if manifest(root)!=rows or observed(gitdir)!=installed or observe(gitdir,branch)!=refs:
        raise ValueError("export, index or refs changed")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(2)
    try:
        verify(sys.argv[1],sys.argv[2].encode(),sys.argv[3].encode())
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
