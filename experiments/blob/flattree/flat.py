"""Write a flat tree in a private standalone SHA-1 test repository."""
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from indexfile.verify import load
from indexsnapshot.snapshot import project
from looseread.read import read
from treewrite.write import write


def flat(gitdir):
    packet = project(load(gitdir))
    body = subprocess.run([HERE/"candidate"],input=packet,check=True,
                          stdout=subprocess.PIPE).stdout
    objects = gitdir/"objects"
    ids = set()
    while packet:
        ids.add(packet[:20].hex().encode())
        packet = packet[22+int.from_bytes(packet[20:22],"big"):]
    for oid in ids:
        if read(objects,oid)[0] != b"blob":
            raise ValueError("expected a blob")
    return write(objects,body)


if __name__ == "__main__":
    if sys.argv[1:] != ["write-tree"]:
        sys.exit(2)
    try:
        result = flat(Path(".git"))
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
    sys.stdout.buffer.write(result+b"\n")
