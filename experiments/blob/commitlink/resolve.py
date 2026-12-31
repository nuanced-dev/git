"""Resolve exactly one link from a verified loose commit."""
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "looseread"))
from read import KINDS, read

SELECTORS = ("^{tree}", "^1", "^2")


def resolve(root, oid, selector):
    op = SELECTORS.index(selector)
    kind, body = read(root, oid)
    packet = bytes([KINDS.index(kind), op]) + body
    result = subprocess.run([HERE / "candidate"], input=packet, stdout=subprocess.PIPE,
                            check=True).stdout
    expected, target = result[0], result[1:]
    actual, data = read(root, target)
    if actual != KINDS[expected]:
        raise ValueError("wrong target type")
    return target, actual, data


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit("usage: resolve.py OBJECT_DIRECTORY FULL_ID '^{tree}|^1|^2'")
    try:
        target, _, _ = resolve(sys.argv[1], sys.argv[2].encode("ascii"), sys.argv[3])
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
    sys.stdout.buffer.write(target + b"\n")
