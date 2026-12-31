"""Branch-aware directory status in a stable loose repository without an upstream."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from normalstatus.cli import status as directory_status
from ancestorpath.cli import snapshot


def header(head,line,branch,tip):
    packet = bytes([len(head)])+head+line+tip+branch
    return subprocess.check_output([HERE/"candidate"],input=packet)


def status(query):
    directory = Path(".git")
    before = snapshot(directory)
    row = header(*before,before[1][:40])
    changes = directory_status(query)
    if snapshot(directory)!=before:
        raise ValueError("changed HEAD or branch tip")
    return row+changes


if __name__=="__main__":
    flags = ["--literal-pathspecs","status","--porcelain=v1","-z","--branch","--no-renames","--"]
    if sys.argv[1:-1]!=flags:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(status(os.fsencode(sys.argv[-1])))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
