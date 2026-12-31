"""Create an absent version 2 index from an attached first-parent snapshot."""
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from recursivetree.cli import listing, snapshot

LOCK = "index.lock"
LIMIT = 1 << 20


def batch(prev,entries):
    packet = len(prev).to_bytes(2,"big")+prev+b"".join(
        oid+len(path).to_bytes(2,"big")+path for path,oid in entries)
    return subprocess.check_output([HERE/"candidate"],input=packet)


def encode(entries):
    names = {path for path,_ in entries}
    if len(names)!=len(entries):
        raise ValueError("duplicate file")
    for path in names:
        if len(path)>4094 or any(path[:i] in names for i,c in enumerate(path) if c==47):
            raise ValueError("file-directory conflict or oversized path")
    header = subprocess.check_output([HERE.parent/"indexheader/candidate"],
                                     input=b"\0"+len(entries).to_bytes(4,"little"))
    body = bytearray(header)
    prev = b""
    for start in range(0,len(entries),128):
        group = entries[start:start+128]
        body.extend(batch(prev,group))
        if len(body)+20>LIMIT:
            raise ValueError("index limit")
        prev = group[-1][0]
    return bytes(body)+hashlib.sha1(body).digest()


def absent(fd):
    try:
        os.stat("index",dir_fd=fd,follow_symlinks=False)
    except FileNotFoundError:
        return
    raise FileExistsError("index")


def owns(directory, identity):
    try:
        now = os.stat(LOCK, dir_fd=directory, follow_symlinks=False)
    except FileNotFoundError:
        return False
    return os.path.samestat(identity, now)


def install(gitdir, depth):
    directory = os.open(gitdir, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fd = os.open(LOCK, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600, dir_fd=directory)
        identity = None
        try:
            with os.fdopen(fd, "wb", buffering=0) as lock:
                identity = os.fstat(fd)
                absent(directory)
                before = snapshot(gitdir)
                records = bytes(listing(gitdir,depth)).split(b"\0")[:-1]
                entries = [(r[53:],bytes.fromhex(r[12:52].decode("ascii"))) for r in records]
                proposed = encode(entries)
                remaining = memoryview(proposed)
                while remaining:
                    n = os.write(fd, remaining)
                    if n <= 0:
                        raise OSError("short index write")
                    remaining = remaining[n:]
                os.fsync(fd)
            if not owns(directory, identity) or snapshot(gitdir)!=before:
                raise OSError("lock or HEAD changed")
            os.link(LOCK,"index",src_dir_fd=directory,dst_dir_fd=directory,follow_symlinks=False)
        finally:
            if identity is not None and owns(directory, identity):
                os.unlink(LOCK, dir_fd=directory)
        os.fsync(directory)
    finally:
        os.close(directory)


if __name__=="__main__":
    if len(sys.argv)!=3 or sys.argv[1]!="read-tree":
        sys.exit(2)
    match = re.fullmatch(r"HEAD(?:~(0|[1-9][0-9]?))?",sys.argv[2])
    if not match:
        sys.exit(128)
    try:
        install(Path(".git"),int(match[1] or 0))
    except (OSError,ValueError,zlib.error,subprocess.CalledProcessError):
        sys.exit(128)
