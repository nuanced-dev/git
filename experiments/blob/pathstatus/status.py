"""Read one tracked path in a stable private repository."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from stagediff.diff import diff as cached
from workdiff.diff import diff as unstaged

FLAGS = ["--literal-pathspecs","status","--porcelain=v1","-z","-uno","--no-renames","--"]


def column(row, path):
    if not row:
        return b" "
    if row[:1] not in (b"A", b"M", b"D") or row[1:] != b"\0"+path+b"\0":
        raise ValueError("unexpected diff record")
    return row[:1]


def status(root, path):
    x = column(cached(Path(root)/".git", path), path)
    y = b" " if x == b"D" else column(unstaged(root, path), path)
    return subprocess.run([HERE/"candidate"], input=x+y+path, check=True,
                          stdout=subprocess.PIPE).stdout


if __name__ == "__main__":
    if sys.argv[1:-1] != FLAGS:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(status(".",os.fsencode(sys.argv[-1])))
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
