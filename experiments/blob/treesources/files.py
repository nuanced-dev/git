"""Return framed path and content pairs after checking the whole source tree."""
import hashlib
import subprocess
import sys
import zlib

from looseread.read import load
from treedirs.dirs import check
from twolevel.files import pairs, prepare


def fields(*values):
    return b"".join(len(v).to_bytes(2, "big")+v for v in values)


def read(root, files):
    for path, oid in files:
        name = oid[:2]+b"/"+oid[2:]
        raw = load(root, name)
        digest = hashlib.sha1(raw).hexdigest().encode()
        yield (path, raw[raw.index(0)+1:], name, digest, raw)


def packet(start, files, sources, frame):
    return start+pairs(files)+b"".join(fields(*row) for row in sources)+frame


def listing(root, oid):
    start, files, frame = prepare(root, oid)
    sources = list(read(root, files))
    check("treesources", packet(start, files, sources, frame))
    return b"".join(fields(p, body) for p, body, *_ in sources)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(listing(sys.argv[1], sys.argv[2].encode()))
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
