"""Tracked-only porcelain v1 for stable private SHA-1 repositories."""
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from headref.head import head
from commitlink.resolve import resolve
from trackedpaths.paths import tracked
from pathstatus.status import status

FLAGS = ["status", "--porcelain=v1", "-z", "-uno", "--no-renames"]


def report(root):
    directory = Path(root)/".git"
    tree, _, _ = resolve(directory/"objects",head(directory),"^{tree}")
    paths = tracked(directory,tree)
    packet = bytearray()
    for name in paths.split(b"\0")[:-1]:
        row = status(root,name)
        if row and row[2:] != b" "+name+b"\0":
            raise ValueError("mismatched status row")
        packet.extend((row[:2] if row else b"  ")+len(name).to_bytes(2,"big")+name)
    return subprocess.run([HERE/"candidate"],input=packet,check=True,stdout=subprocess.PIPE).stdout


if __name__ == "__main__":
    if sys.argv[1:] != FLAGS:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(report("."))
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
