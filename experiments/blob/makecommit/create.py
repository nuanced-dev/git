"""One -m argument, fixed identity, SHA-1, no ref updates."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from looseread.read import read
from commitwrite.write import write


def create(objects,tree,parents,msg):
    if len(parents) > 2 or len(set(parents)) != len(parents):
        raise ValueError("expected distinct parents")
    msg.decode("utf-8")
    if b"\0" in msg or len(msg) >= 10000:
        raise ValueError("unsupported message")
    if read(objects,tree)[0] != b"tree":
        raise ValueError("expected tree")
    for p in parents:
        if read(objects,p)[0] != b"commit":
            raise ValueError("expected commit")
    packet = bytes([len(parents)])+tree+b"".join(parents)+msg
    body = subprocess.run([HERE/"candidate"],input=packet,check=True,stdout=subprocess.PIPE).stdout
    return write(objects,body)


if __name__ == "__main__":
    args = [os.fsencode(x) for x in sys.argv[1:]]
    if (len(args) not in (4,6,8) or args[0] != b"commit-tree" or args[-2] != b"-m"
            or any(x != b"-p" for x in args[2:-2:2])):
        sys.exit(2)
    try:
        result = create(Path(".git/objects"),args[1],args[3:-2:2],args[-1])
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(2)
    sys.stdout.buffer.write(result+b"\n")
