"""Read a literal tree-relative blob from a stable, trusted loose object store."""
import hashlib
import os
from pathlib import Path
import stat
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from treepath.cli import resolve
from looseread.read import kernel

MAX_FRAME = 10000012
MAX_COMPRESSED = 10100000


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


def blob(objects,oid):
    name = kernel(b"\0"+oid)
    raw = load(objects,name)
    digest = hashlib.sha1(raw).hexdigest().encode("ascii")
    packet = oid+name+digest+raw
    if len(raw)<10011:
        result = kernel(b"\1"+packet)
        if result[:1]!=b"\0":
            raise ValueError("expected blob")
        return result[1:]
    reader = HERE.parent/"largeblob" if len(raw)<=100010 else HERE
    return subprocess.run([reader/"candidate"],input=packet,stdout=subprocess.PIPE,check=True).stdout


def main(args):
    if len(args)!=5 or args[0]!="--git-dir" or not args[1] or args[2:4]!=["cat-file","blob"]:
        return 2
    objects = Path(args[1])/"objects"
    try:
        directory,oid = resolve(objects,os.fsencode(args[4]))
        if directory:
            return 128
        data = blob(objects,oid)
    except (OSError,ValueError,zlib.error,subprocess.CalledProcessError):
        return 128
    sys.stdout.buffer.write(data)
    return 0


if __name__=="__main__":
    sys.exit(main(sys.argv[1:]))
