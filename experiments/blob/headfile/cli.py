"""Read one tracked file from a standalone loose SHA-1 Git directory."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from headref.head import head
from showfile.show import show


def read_file(gitdir, request):
    path = subprocess.run([HERE / "candidate"], input=request, stdout=subprocess.PIPE,
                          check=True).stdout
    tip = head(gitdir)
    return show(Path(gitdir) / "objects", tip, path)


if __name__ == "__main__":
    if (len(sys.argv) != 6 or sys.argv[1] != "--git-dir" or not sys.argv[2]
            or sys.argv[3] != "show" or sys.argv[5] != "--"):
        sys.exit(2)
    try:
        data = read_file(sys.argv[2], os.fsencode(sys.argv[4]))
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
    sys.stdout.buffer.write(data)
