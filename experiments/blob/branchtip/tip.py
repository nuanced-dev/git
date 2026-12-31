"""Check one expected short branch and ID in a stable loose files repository."""
import os
from pathlib import Path
import re
import subprocess
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from directref.branch import regular


def observe(directory, name):
    if not re.fullmatch(rb"[a-z][a-z0-9-]{0,62}", name):
        raise ValueError("unsupported branch")
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY
    fd = os.open(directory, flags)
    try:
        head = regular(fd, b"HEAD", 80)
        for component in (b"refs", b"heads"):
            child = os.open(component, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        line = regular(fd, name, 41)
    finally:
        os.close(fd)
    if len(line) != 41:
        raise ValueError("bad ref length")
    return head, line


def check(directory, name, tip):
    if len(tip) != 40:
        raise ValueError("bad ID length")
    head, line = observe(directory, name)
    subprocess.run([here / "candidate"], check=True,
                   input=bytes([len(head)]) + head + line + tip + name)


if __name__ == "__main__":
    try:
        check(*map(os.fsencode, sys.argv[1:]))
    except (ValueError, OSError, subprocess.CalledProcessError, TypeError):
        sys.exit(2)
