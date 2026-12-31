"""Print stage-zero rows from one existing, bounded index in a standalone Git directory."""
import hashlib
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from indexfile.verify import load


if __name__ == "__main__":
    if len(sys.argv) != 6 or sys.argv[1] != "--git-dir" or sys.argv[3:] != ["ls-files", "--stage", "-z"]:
        sys.exit(2)
    try:
        data = load(sys.argv[2])
        packet = hashlib.sha1(data[:-20]).digest() + data
        subprocess.run([HERE / "candidate"], input=packet, check=True)
    except (OSError, ValueError, subprocess.CalledProcessError):
        sys.exit(2)
