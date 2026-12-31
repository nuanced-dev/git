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


def grouped(prefix,found,entries):
    tracked_dirs = set()
    for path in entries:
        if path.startswith(prefix+b"/"):
            parent = path.rsplit(b"/",1)[0]
            while parent not in tracked_dirs:
                tracked_dirs.add(parent)
                if parent==prefix:
                    break
                parent = parent.rsplit(b"/",1)[0]
    if prefix not in tracked_dirs:
        raise ValueError("expected a directory with staged descendants")
    result = set()
    for path in found-entries.keys():
        parent = prefix
        for part in path[len(prefix)+1:].split(b"/")[:-1]:
            parent += b"/"+part
            if parent not in tracked_dirs:
                result.add(parent+b"/")
                break
        else:
            result.add(path)
    return result


def status(query):
    prefix = query.removesuffix(b"/")
    if any(part in (b"",b".",b"..",b".git") for part in prefix.split(b"/")):
        raise ValueError("expected canonical directory")
    entries,rows = staged()
    found = discover(prefix)
    result = tracked([prefix+b"/"])
    result.extend(untracked(prefix,grouped(prefix,found,entries)))
    if discover(prefix)!=found or staged()[1]!=rows:
        raise ValueError("changed observations")
    return result


if __name__=="__main__":
    flags = ["--literal-pathspecs","status","--porcelain=v1","-z","--no-renames","--"]
    if sys.argv[1:7]!=flags or len(sys.argv)!=8:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(status(os.fsencode(sys.argv[7])))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
