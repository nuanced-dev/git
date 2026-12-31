"""List regular untracked files beneath one literal linked directory."""
import os
from pathlib import Path
import stat
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from linkedfiles.cli import select


def scan(query):
    base = b"."
    for part in query[:-1].split(b"/"):
        if part in (b"",b".",b"..",b".git"):
            raise ValueError("noncanonical directory")
        base += b"/"+part
        if not stat.S_ISDIR(os.lstat(base).st_mode) or os.path.lexists(base+b"/.git"):
            raise ValueError("unsafe directory")
    pending = [query]
    names = []
    remaining = 256
    while pending:
        folder = pending.pop()
        with os.scandir(folder) as entries:
            for entry in entries:
                remaining -= 1
                if remaining<0 or entry.name==b".git" or len(entry.path)>4094:
                    raise ValueError("unsupported directory")
                if entry.is_dir(follow_symlinks=False):
                    pending.append(entry.path+b"/")
                elif entry.is_file(follow_symlinks=False):
                    names.append(entry.path)
                else:
                    raise ValueError("expected regular file")
    return sorted(names)


def others(query):
    if not query.endswith(b"/") or len(query)>4095:
        raise ValueError("expected a literal directory")
    observed = scan(query)
    tracked = select([query]).split(b"\0")[:-1]
    if len(tracked)>128 or len(observed)>128:
        raise ValueError("selection too large")
    data = bytearray()
    for path in observed:
        packet = b"".join(len(p).to_bytes(4,"big")+p for p in [query[:-1],path,*tracked])
        data.extend(subprocess.check_output([HERE/"candidate"],input=packet))
    if observed!=scan(query) or tracked!=select([query]).split(b"\0")[:-1]:
        raise ValueError("changed observations")
    return data


if __name__=="__main__":
    if len(sys.argv)!=7 or sys.argv[1:6]!=["--literal-pathspecs","ls-files","--others","-z","--"]:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(others(os.fsencode(sys.argv[6])))
    except (OSError,ValueError,subprocess.CalledProcessError):
        sys.exit(128)
