"""Project one existing index into ordered writer packets without filesystem edits."""
import hashlib
from pathlib import Path
import subprocess
import sys

CANDIDATE = Path(__file__).resolve().with_name("candidate")
LIMIT = 1 << 20


def project(index):
    if len(index) > LIMIT:
        raise ValueError("oversized index")
    packet = hashlib.sha1(index[:-20]).digest()+index
    return subprocess.run([CANDIDATE], input=packet, check=True, stdout=subprocess.PIPE).stdout


if __name__ == "__main__":
    if len(sys.argv) != 1:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(project(sys.stdin.buffer.read(LIMIT+1)))
    except (ValueError, OSError, subprocess.CalledProcessError):
        sys.exit(2)
