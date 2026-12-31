"""Write raw blobs to a trusted, private SHA-1 object store."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from loosewrite.write import install
from largeblob.cli import load, kernel


def write(root, body):
    raw = subprocess.run([HERE / "candidate"], input=body,
                         stdout=subprocess.PIPE, check=True).stdout
    oid = hashlib.sha1(raw).hexdigest().encode("ascii")
    name = kernel(b"\0" + oid)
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
            install(fanout, leaf, zlib.compress(raw))
            os.fsync(fanout)
        finally:
            os.close(fanout)
        os.fsync(parent)
    finally:
        os.close(parent)

    if load(root, name) != raw:
        raise ValueError("conflicting object")
    return oid


if __name__ == "__main__":
    if len(sys.argv) != 6 or sys.argv[1] != "--git-dir" or not sys.argv[2] or sys.argv[3:] != ["hash-object", "-w", "--stdin"]:
        sys.exit(2)
    try:
        oid = write(Path(sys.argv[2])/"objects", sys.stdin.buffer.read(100000))
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
    sys.stdout.buffer.write(oid + b"\n")
