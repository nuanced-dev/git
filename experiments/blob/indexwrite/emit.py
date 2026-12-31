"""Emit a complete v2 index from length-delimited synthetic entries."""
import hashlib
from pathlib import Path
import subprocess
import sys

CANDIDATE = Path(__file__).resolve().with_name("candidate")
MAX_PACKET = 128 * (22 + 4094)


def render(packet):
    if len(packet) > MAX_PACKET:
        raise ValueError("oversized snapshot")

    def encode(trailer):
        return subprocess.run([CANDIDATE], input=trailer+packet, check=True,
                              stdout=subprocess.PIPE).stdout

    first = encode(bytes(20))
    if len(first) < 32 or first[-20:] != bytes(20):
        raise ValueError("invalid initial index")
    content = first[:-20]
    digest = hashlib.sha1(content).digest()
    result = encode(digest)
    if result != content+digest:
        raise ValueError("index changed during serialization")
    return result


if __name__ == "__main__":
    if len(sys.argv) != 1:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(render(sys.stdin.buffer.read(MAX_PACKET+1)))
    except (ValueError, OSError, subprocess.CalledProcessError):
        sys.exit(2)
