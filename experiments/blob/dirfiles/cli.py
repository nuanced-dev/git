"""List staged paths matching one or more literal queries."""
import os
from pathlib import Path
import subprocess
import sys


HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from bigcached.cli import staged


def field(path):
    if not 1<=len(path)<=4094:
        raise ValueError("unsupported path length")
    return len(path).to_bytes(2,"big")+path


def select(paths,universe):
    batch = b"".join(field(p) for p in universe)
    chosen = set()
    for query in set(paths):
        directory = query.endswith(b"/")
        prefix = query.removesuffix(b"/")
        if any(part in (b"",b".",b"..") for part in prefix.split(b"/")):
            raise ValueError("expected a canonical literal path")
        request = bytes([directory])+field(prefix)+batch
        data = subprocess.check_output([HERE/"candidate"],input=request)
        if data and not data.endswith(b"\0"):
            raise ValueError("truncated name")
        chosen.update(data.split(b"\0")[:-1])
    return sorted(chosen)


def listing(paths,stage):
    entries,rows = staged()
    records = dict(zip(entries,rows,strict=True))
    names = select(paths,entries)
    if stage:
        return b"".join(records[p] for p in names)
    return b"".join(p+b"\0" for p in names)


if __name__=="__main__":
    if (len(sys.argv)<6 or sys.argv[1:3]!=["--literal-pathspecs","ls-files"]
            or sys.argv[3] not in ("-z","-sz") or sys.argv[4]!="--"):
        sys.exit(2)
    try:
        sys.stdout.buffer.write(listing([os.fsencode(x) for x in sys.argv[5:]],sys.argv[3]=="-sz"))
    except (OSError,ValueError,subprocess.CalledProcessError):
        sys.exit(128)
