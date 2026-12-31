"""Read from a trusted SHA-1 object directory using a sibling checked binary."""
import hashlib
import os
from pathlib import Path
import stat
import subprocess
import sys
import zlib

KERNEL = Path(__file__).resolve().with_name("candidate")
KINDS = (b"blob", b"tree", b"commit")
MAX_FRAME = 10011
MAX_COMPRESSED = 65536


def kernel(data):
    result = subprocess.run([KERNEL], input=data, stdout=subprocess.PIPE, check=True)
    return result.stdout


def load(root, name):
    directory, leaf = name.split(b"/")
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY
    parent = os.open(root, flags)
    try:
        fanout = os.open(directory, flags, dir_fd=parent)
        try:
            fd = os.open(leaf, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fanout)
            with os.fdopen(fd, "rb") as stream:
                if not stat.S_ISREG(os.fstat(fd).st_mode):
                    raise ValueError("not a regular file")
                data = stream.read(MAX_COMPRESSED + 1)
        finally:
            os.close(fanout)
    finally:
        os.close(parent)
    if len(data) > MAX_COMPRESSED:
        raise ValueError("compressed object too large")
    codec = zlib.decompressobj()
    raw = codec.decompress(data, MAX_FRAME + 1)
    if len(raw) > MAX_FRAME or not codec.eof or codec.unused_data or codec.unconsumed_tail:
        raise ValueError("expected one complete bounded zlib stream")
    return raw


def read(root, oid):
    name = kernel(b"\0" + oid)
    raw = load(root, name)
    digest = hashlib.sha1(raw).hexdigest().encode("ascii")
    result = kernel(b"\1" + oid + name + digest + raw)
    return KINDS[result[0]], result[1:]


def main(args):
    if len(args) != 3:
        sys.exit("usage: read.py OBJECT_DIRECTORY {-t|blob|tree|commit} FULL_ID")
    root, mode, oid = args
    try:
        kind, body = read(root, oid.encode("ascii"))
        if mode == "-t":
            output = kind + b"\n"
        elif mode.encode("ascii") == kind:
            output = body
        else:
            raise ValueError("type mismatch")
    except (OSError, ValueError, zlib.error, subprocess.CalledProcessError):
        sys.exit(2)
    sys.stdout.buffer.write(output)


if __name__ == "__main__":
    main(sys.argv[1:])
