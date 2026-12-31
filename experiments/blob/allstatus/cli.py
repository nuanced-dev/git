"""Porcelain status for one existing literal directory without ignore rules."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from dirstatus.cli import field, status as tracked, staged
from statall.cli import discover


def untracked(prefix,names):
    packet = b"\x01"+field(prefix)+b"".join(field(p) for p in sorted(names))
    return subprocess.check_output([HERE/"candidate"],input=packet)


def status(query):
    prefix = query.removesuffix(b"/")
    if any(part in (b"",b".",b"..",b".git") for part in prefix.split(b"/")):
        raise ValueError("expected canonical directory")
    entries,rows = staged()
    found = discover(prefix)
    result = tracked([prefix+b"/"])
    result.extend(untracked(prefix,found-entries.keys()))
    if discover(prefix)!=found or staged()[1]!=rows:
        raise ValueError("changed observations")
    return result


if __name__=="__main__":
    flags = ["--literal-pathspecs","status","--porcelain=v1","-z","--untracked-files=all","--no-renames","--"]
    if sys.argv[1:8]!=flags or len(sys.argv)!=9:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(status(os.fsencode(sys.argv[8])))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
