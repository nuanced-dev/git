"""Resolve one direct loose branch in a trusted, stable Git directory."""
from pathlib import Path
import os
import stat
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from looseread.read import read


def kernel(packet):
    return subprocess.run([HERE / "candidate"], input=packet, stdout=subprocess.PIPE,
                          check=True).stdout


def regular(parent, leaf, limit):
    fd = os.open(leaf, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=parent)
    with os.fdopen(fd, "rb") as stream:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("expected a regular file")
        data = stream.read(limit+1)
    if len(data) > limit:
        raise ValueError("oversized reference")
    return data


def commit(gitdir, line):
    oid = kernel(b"\1" + line)
    kind, _ = read(Path(gitdir) / "objects", oid)
    if kind != b"commit":
        raise ValueError("expected a commit")
    return oid


def branch(gitdir, name):
    leaf = kernel(b"\2" + name)
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    directory = os.open(gitdir, flags)
    try:
        for component in (b"refs", b"heads"):
            child = os.open(component, flags, dir_fd=directory)
            os.close(directory)
            directory = child
        line = regular(directory, leaf, 41)
    finally:
        os.close(directory)
    return commit(gitdir, line)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: branch.py GIT_DIRECTORY SHORT_NAME")
    try:
        oid = branch(sys.argv[1], os.fsencode(sys.argv[2]))
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
    sys.stdout.buffer.write(oid + b"\n")
