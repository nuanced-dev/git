"""Write a bounded nested tree in a private standalone SHA-1 test repository."""
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from indexfile.verify import load
from indexsnapshot.snapshot import project
from nestedtree.nested import level, run
from largeblob.cli import load as inflate
import hashlib


def nested(gitdir):
    packet = project(load(gitdir))
    objects = gitdir/"objects"
    rows = []
    while packet:
        n = int.from_bytes(packet[20:22],"big")
        if not n or len(packet) < 22+n:
            raise ValueError("bad snapshot")
        rows.append((packet[:20],packet[22:22+n]))
        packet = packet[22+n:]
    for oid in {i for i,_ in rows}:
        text = oid.hex().encode("ascii")
        name = text[:2]+b"/"+text[2:]
        raw = inflate(objects,name)
        digest = hashlib.sha1(raw).hexdigest().encode("ascii")
        run(HERE,oid+name+digest+raw)
    return level(objects,rows)


if __name__ == "__main__":
    if sys.argv[1:] != ["write-tree"]:
        sys.exit(2)
    try:
        result = nested(Path(".git"))
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
    sys.stdout.buffer.write(result+b"\n")
