"""One tracked path in a stable, private SHA-1 repository."""
import os
from pathlib import Path
import stat
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from indexlookup.lookup import staged

DIR = os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY
FLAGS = ["--literal-pathspecs","diff","--no-renames","--name-status","-z","--"]


def worktree(root, path):
    parts = path.split(b"/")
    if any(p.lower() in (b"", b".", b"..", b".git") for p in parts):
        raise ValueError("unsafe path")
    parent = os.open(root, DIR)
    try:
        for part in parts[:-1]:
            try:
                child = os.open(part, DIR, dir_fd=parent)
            except FileNotFoundError:
                return None
            os.close(parent)
            parent = child
            try:
                os.stat(b".git", dir_fd=parent, follow_symlinks=False)
            except FileNotFoundError:
                continue
            raise ValueError("nested repository")
        try:
            fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        except FileNotFoundError:
            return None
        with os.fdopen(fd, "rb") as stream:
            before = os.fstat(fd)
            if not stat.S_ISREG(before.st_mode) or before.st_mode & 0o111:
                raise ValueError("unsupported mode")
            data = stream.read(10000)
            after = os.fstat(fd)
            if (before.st_size != len(data) or before.st_mtime_ns != after.st_mtime_ns
                    or before.st_ctime_ns != after.st_ctime_ns):
                raise ValueError("oversized or changing file")
            return data
    finally:
        os.close(parent)


def diff(root, path):
    old = staged(Path(root)/".git", path)
    new = worktree(root, path)
    packet = bytes([new is not None])+len(old).to_bytes(2,"big")+old+(new or b"")
    code = subprocess.run([HERE/"candidate"], input=packet, check=True, stdout=subprocess.PIPE).stdout
    if code == b"\0":
        return b""
    if code not in (b"M", b"D"):
        raise ValueError("status")
    return code+b"\0"+path+b"\0"


if __name__ == "__main__":
    if sys.argv[1:-1] != FLAGS:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(diff(".", os.fsencode(sys.argv[-1])))
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
