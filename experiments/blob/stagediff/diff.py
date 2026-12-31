"""One literal root-relative regular path from a stable private repository."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from commitlink.resolve import resolve
from headref.head import head
from indexlookup.lookup import load, project, select
from listtree.cli import listing
from looseread.read import read


def prior(directory, path):
    tree, _, _ = resolve(directory / "objects", head(directory), "^{tree}")
    parts = path.split(b"/")
    for i, part in enumerate(parts):
        rows = listing(directory, tree)
        for row in rows.split(b"\0")[:-1]:
            meta, name = row.split(b"\t", 1)
            if name != part:
                continue
            mode, kind, oid = meta.split()
            if i == len(parts)-1:
                if mode != b"100644":
                    raise ValueError("directory query")
                return oid
            if kind != b"tree":
                return None
            tree = oid
            break
        else:
            return None


def diff(directory, path):
    data = load(directory)
    new = select(data, path)
    if new is None:
        packet = project(data)
        while packet:
            size = int.from_bytes(packet[20:22], "big")
            if packet[22:22+size].startswith(path+b"/"):
                raise ValueError("index directory")
            packet = packet[22+size:]
    old = prior(directory, path)
    for oid in (old, new):
        if oid is not None and read(directory / "objects", oid)[0] != b"blob":
            raise ValueError("expected blob")
    a, b = old or b"", new or b""
    result = subprocess.run([HERE / "candidate"], input=bytes([len(a)])+a+b,
                            check=True, stdout=subprocess.PIPE).stdout
    if result == b"\0":
        return b""
    if result not in (b"A", b"M", b"D"):
        raise ValueError("status")
    return result+b"\0"+path+b"\0"


if __name__ == "__main__":
    flags = ["--literal-pathspecs", "diff", "--cached", "--no-renames", "--name-status", "-z", "--"]
    if sys.argv[1:-1] != flags:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(diff(Path(".git"), os.fsencode(sys.argv[-1])))
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
