"""Read a stage-zero blob from a trusted standalone Git directory."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from indexfile.verify import load
from indexsnapshot.snapshot import project
from looseread.read import read


def select(data, path):
    if len(path) > 4094:
        raise ValueError("path too long")
    packet = len(path).to_bytes(2, "big") + path + project(data)
    result = subprocess.run([HERE / "candidate"], input=packet, stdout=subprocess.PIPE)
    if result.returncode == 1:
        return None
    result.check_returncode()
    if len(result.stdout) != 40:
        raise ValueError("invalid ID")
    return result.stdout


def staged(gitdir, path):
    oid = select(load(gitdir), path)
    if oid is None:
        raise ValueError("absent")
    kind, body = read(Path(gitdir) / "objects", oid)
    if kind != b"blob":
        raise ValueError("wrong target")
    return body


if __name__ == "__main__":
    if len(sys.argv) != 6 or sys.argv[1] != "--git-dir" or sys.argv[3] != "show" or sys.argv[5] != "--":
        sys.exit(2)
    arg = os.fsencode(sys.argv[4])
    if not arg.startswith(b":") or (arg[1:2].isdigit() and arg[2:3] == b":"):
        sys.exit(2)
    try:
        sys.stdout.buffer.write(staged(sys.argv[2], arg[1:]))
    except (ValueError, OSError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
