"""Read an explicit loose commit and emit its complete checked sources."""
import subprocess
import sys
import zlib

from commitdiff.diff import source
from treedirs.dirs import check
from treesources.files import prepare, packet, read, fields


def snapshot(root, tree):
    start, files, frame = prepare(root, tree)
    sources = list(read(root, files))
    # Only the Rattle selector supplies the expected root ID.
    return packet(start[40:], files, sources, frame), sources


def listing(root, oid):
    header, tree = source(root, oid)
    data, sources = snapshot(root, tree)
    check("commitsources", header+data)
    return b"".join(fields(p, body) for p, body, *_ in sources)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(listing(sys.argv[1], sys.argv[2].encode()))
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
