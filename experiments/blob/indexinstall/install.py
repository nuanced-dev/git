"""Full snapshot replacement in a trusted, private, standalone Git directory."""
import hashlib
import os
from pathlib import Path
import stat
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from indexwrite.emit import render

LIMIT = 1 << 20
LOCK = "index.lock"


def read_index(directory):
    try:
        fd = os.open("index", os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=directory)
    except FileNotFoundError:
        return None
    with os.fdopen(fd, "rb") as f:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("expected a regular index")
        data = f.read(LIMIT+1)
        if len(data) > LIMIT:
            raise ValueError("oversized index")
        return data


def decide(expected, current, proposed):
    before = b"" if expected is None else expected
    old = b"" if current is None else current
    if max(len(before),len(old),len(proposed)) > LIMIT:
        raise ValueError("oversized snapshot")
    packet = (struct.pack(">BBII", expected is not None, current is not None,
                          len(before), len(old)) + hashlib.sha1(old[:-20]).digest()
              + hashlib.sha1(proposed[:-20]).digest() + before + old + proposed)
    result = subprocess.run([HERE / "candidate"], input=packet, capture_output=True)
    if result.returncode or result.stdout not in (b"install", b"unchanged"):
        raise ValueError("stale or invalid snapshot")
    return result.stdout


def owns(directory, identity):
    try:
        now = os.stat(LOCK, dir_fd=directory, follow_symlinks=False)
    except FileNotFoundError:
        return False
    return os.path.samestat(identity, now)


def install(gitdir, expected, packet):
    """Pass None for expected absence, otherwise exact previous file bytes."""
    proposed = render(packet)
    directory = os.open(gitdir, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fd = os.open(LOCK, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600, dir_fd=directory)
        identity = None
        published = False
        try:
            with os.fdopen(fd, "wb", buffering=0) as lock:
                identity = os.fstat(fd)
                action = decide(expected, read_index(directory), proposed)
                if action == b"unchanged":
                    return action
                remaining = memoryview(proposed)
                while remaining:
                    n = os.write(fd, remaining)
                    if n <= 0:
                        raise OSError("short index write")
                    remaining = remaining[n:]
                os.fsync(fd)
            if not owns(directory, identity):
                raise OSError("index lock replaced")
            os.replace(LOCK, "index", src_dir_fd=directory, dst_dir_fd=directory)
            published = True
            os.fsync(directory)
            return action
        finally:
            if not published and identity is not None and owns(directory, identity):
                os.unlink(LOCK, dir_fd=directory)
    finally:
        os.close(directory)
