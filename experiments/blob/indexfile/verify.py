"""Read one bounded regular index from a trusted standalone Git directory."""
import hashlib
import os
from pathlib import Path
import stat
import subprocess
import sys

HERE = Path(__file__).resolve().parent
LIMIT = 1 << 20


def load(gitdir):
    directory = os.open(gitdir, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fd = os.open("index", os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=directory)
        with os.fdopen(fd, "rb") as stream:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise ValueError("expected a regular index")
            data = stream.read(LIMIT+1)
    finally:
        os.close(directory)
    if len(data) > LIMIT:
        raise ValueError("oversized index")
    return data


def verify(gitdir):
    data = load(gitdir)
    packet = hashlib.sha1(data[:-20]).digest()+data
    result = subprocess.run([HERE / "candidate"], input=packet, stdout=subprocess.PIPE,
                            check=True).stdout
    return int.from_bytes(result[:4], "big"), result[4:]


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(2)
    try:
        count, _ = verify(sys.argv[1])
    except (OSError, ValueError, subprocess.CalledProcessError):
        sys.exit(2)
    print(count)
