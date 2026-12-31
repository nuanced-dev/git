"""Install one bounded blob in a trusted private SHA-1 object directory."""
import hashlib
import os
from pathlib import Path
import secrets
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "looseread"))
from read import load


def kernel(data):
    return subprocess.run([HERE / "candidate"], input=data, stdout=subprocess.PIPE,
                          check=True).stdout


def install(directory, leaf, compressed):
    temp = b"tmp_blob_" + secrets.token_hex(16).encode()
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                 0o600, dir_fd=directory)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(compressed)
            stream.flush()
            os.fchmod(stream.fileno(), 0o444)
            os.fsync(stream.fileno())
        try:
            os.link(temp, leaf, src_dir_fd=directory, dst_dir_fd=directory,
                    follow_symlinks=False)
        except FileExistsError:
            return False
        return True
    finally:
        os.unlink(temp, dir_fd=directory)


def write(root, body):
    raw = kernel(b"\0" + body)
    oid = hashlib.sha1(raw).hexdigest().encode("ascii")
    request = oid + len(body).to_bytes(2, "big") + body
    prepared = kernel(b"\1" + request)
    name = prepared[:41]
    if prepared[41:] != raw:
        raise ValueError("frame changed")
    directory, leaf = name.split(b"/")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    parent = os.open(root, flags)
    try:
        try:
            os.mkdir(directory, mode=0o700, dir_fd=parent)
        except FileExistsError:
            pass
        fanout = os.open(directory, flags, dir_fd=parent)
        try:
            created = install(fanout, leaf, zlib.compress(raw))
            os.fsync(fanout)
        finally:
            os.close(fanout)
        os.fsync(parent)
    finally:
        os.close(parent)
    if not created:
        old = load(root, name)
        if kernel(b"\2" + request + old) != prepared:
            raise ValueError("conflicting object")
    return oid


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: write.py OBJECT_DIRECTORY < blob")
    try:
        oid = write(sys.argv[1], sys.stdin.buffer.read(10000))
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
    sys.stdout.buffer.write(oid + b"\n")
