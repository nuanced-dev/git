"""Read a bounded loose commit:path without invoking Git."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from commitlink.resolve import resolve
from treelink.resolve import lookup


def show(root, commit, path):
    packet = subprocess.run([HERE / "candidate"], input=path, stdout=subprocess.PIPE,
                            check=True).stdout
    oid, kind, data = resolve(root, commit, "^{tree}")
    while packet:
        width = packet[0]
        if not width or len(packet) <= width or kind != b"tree":
            raise ValueError("invalid step")
        oid, kind, data = lookup(root, oid, packet[1:1+width])
        packet = packet[1+width:]
    if kind != b"blob":
        raise ValueError("expected file")
    return data


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit("usage: show.py OBJECT_DIRECTORY COMMIT_ID PATH")
    try:
        data = show(sys.argv[1], sys.argv[2].encode("ascii"), os.fsencode(sys.argv[3]))
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
    sys.stdout.buffer.write(data)
