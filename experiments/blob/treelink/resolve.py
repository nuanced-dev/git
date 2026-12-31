"""Look up one byte-exact name under a loose tree."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "looseread"))
from read import KINDS, read


def lookup(root, oid, name):
    kind, body = read(root, oid)
    packet = bytes([KINDS.index(kind), len(name)]) + name + body
    result = subprocess.run([HERE / "candidate"], input=packet, stdout=subprocess.PIPE,
                            check=True).stdout
    target = result[1:].hex().encode()
    actual, data = read(root, target)
    if actual != KINDS[result[0]]:
        raise ValueError("wrong target type")
    return target, actual, data


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit("usage: resolve.py OBJECT_DIRECTORY TREE_ID NAME")
    try:
        target, _, _ = lookup(sys.argv[1], sys.argv[2].encode("ascii"), os.fsencode(sys.argv[3]))
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
    sys.stdout.buffer.write(target + b"\n")
