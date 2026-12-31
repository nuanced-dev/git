"""Select literal stage-zero paths in a stable private linked checkout."""
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from linkedstage.cli import listing


def field(path):
    if not 1<=len(path)<=4094:
        raise ValueError("unsupported path length")
    return len(path).to_bytes(2,"big")+path


def select(paths):
    rows = listing()
    batch = bytearray()
    prev = b""
    if rows and not rows.endswith(b"\0"):
        raise ValueError("truncated stage listing")
    for row in rows.split(b"\0")[:-1]:
        p = row[50:]
        if p<=prev:
            raise ValueError("unordered stage listing")
        batch.extend(field(p)+row[7:47]+row+b"\0")
        prev = p
    chosen = set()
    for query in set(paths):
        prefix = query.removesuffix(b"/")
        if any(part in (b"",b".",b"..",b".git") for part in prefix.split(b"/")):
            raise ValueError("expected canonical path")
        request = bytes([query.endswith(b"/")])+field(prefix)+batch
        data = subprocess.check_output([HERE/"candidate"],input=request)
        if data and not data.endswith(b"\0"):
            raise ValueError("truncated name")
        chosen.update(data.split(b"\0")[:-1])
    if rows!=listing():
        raise ValueError("index changed")
    return b"".join(p+b"\0" for p in sorted(chosen))


if __name__=="__main__":
    if len(sys.argv)<6 or sys.argv[1:5]!=["--literal-pathspecs","ls-files","-z","--"]:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(select([os.fsencode(x) for x in sys.argv[5:]]))
    except (OSError,ValueError,subprocess.CalledProcessError):
        sys.exit(128)
