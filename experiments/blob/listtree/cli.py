"""Nonrecursive listing of a single bounded loose tree."""
from pathlib import Path
import os
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from looseread.read import read


def listing(directory, oid):
    kind, body = read(Path(directory) / "objects", oid)
    if kind != b"tree":
        raise ValueError("expected a tree")
    return subprocess.run([HERE / "candidate"], input=body, stdout=subprocess.PIPE,
                          check=True).stdout


if __name__ == "__main__":
    if (len(sys.argv) != 6 or sys.argv[1] != "--git-dir" or not sys.argv[2]
            or sys.argv[3:5] != ["ls-tree", "-z"]):
        sys.exit(2)
    try:
        result = listing(sys.argv[2], os.fsencode(sys.argv[5]))
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
    sys.stdout.buffer.write(result)
