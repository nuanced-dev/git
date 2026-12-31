"""Read one tracked file from a standalone loose SHA-1 Git directory."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from ancestor.history import history
from showfile.show import show


def read_file(gitdir, request):
    packet = subprocess.run([HERE / "candidate"], input=request, stdout=subprocess.PIPE,
                          check=True).stdout
    tip = history(Path(gitdir), "HEAD~"+str(packet[0]))[:-1]
    return show(Path(gitdir) / "objects", tip, packet[1:])


if __name__ == "__main__":
    if (len(sys.argv) != 6 or sys.argv[1] != "--git-dir" or not sys.argv[2]
            or sys.argv[3] != "show" or sys.argv[5] != "--"):
        sys.exit(128)
    try:
        data = read_file(sys.argv[2], os.fsencode(sys.argv[4]))
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(128)
    sys.stdout.buffer.write(data)
