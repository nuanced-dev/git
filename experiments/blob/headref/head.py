"""Resolve canonical HEAD in a trusted standalone SHA-1 files repository."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from directref.branch import regular, commit, branch


def head(gitdir):
    directory = os.open(gitdir, os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY)
    try:
        line = regular(directory, b"HEAD", 80)
    finally:
        os.close(directory)
    packet = subprocess.run([HERE / "candidate"], input=line, stdout=subprocess.PIPE,
                            check=True).stdout
    if packet[:1] == b"\1":
        return branch(gitdir, packet[1:])
    if packet[:1] == b"\0":
        return commit(gitdir, packet[1:] + b"\n")
    raise ValueError("invalid tag")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: head.py GIT_DIRECTORY")
    try:
        oid = head(sys.argv[1])
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
    sys.stdout.buffer.write(oid+b"\n")
