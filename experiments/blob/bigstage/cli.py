"""List regular stage-zero files from a private version 2 index."""
import hashlib
from pathlib import Path
import subprocess
import sys


def main():
    path = Path(".git/index")
    if sys.argv[1:] != ["ls-files","-sz"] or path.is_symlink():
        return 128
    if not path.exists():
        return 0
    if not path.is_file():
        return 128
    with path.open("rb") as stream:
        data = stream.read(1048577)
    if not 32 <= len(data) <= 1048576 or hashlib.sha1(data[:-20]).digest()!=data[-20:]:
        return 128
    r = subprocess.run([Path(__file__).resolve().with_name("candidate")],
                       input=data[:-20],stdout=subprocess.PIPE)
    if r.returncode:
        return 128
    sys.stdout.buffer.write(r.stdout)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except OSError:
        sys.exit(128)
