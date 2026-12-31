"""Tracked porcelain status for literal files and directories in a stable private repository."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from bigwork.cli import working, staged, blob
from recursivediff.cli import files, snapshot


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
        mask = subprocess.check_output([HERE/"candidate"],input=request)
        if len(mask)!=len(universe) or any(bit>1 for bit in mask):
            raise ValueError("invalid selection mask")
        chosen.update(p for p,bit in zip(universe,mask) if bit)
    return sorted(chosen)


def status(paths):
    directory = Path(".git")
    before = snapshot(directory)
    head = files(directory,0)
    entries,rows = staged()
    seen = {}
    output = bytearray()
    for path in select(paths,sorted(head.keys() | entries.keys())):
        old = head.get(path,b"")
        new = entries.get(path,b"")
        if not old and not new:
            raise ValueError("expected tracked literal file")
        if new:
            a = blob(directory/"objects",new)
            present,b = seen[path] = working(path)
        else:
            a,present,b = b"",False,b""
        packet = bytes([present])+len(path).to_bytes(2,"big")+len(a).to_bytes(4,"big")
        packet += bytes([bool(old),bool(new)])+old+new+path+a+b
        output.extend(subprocess.check_output([HERE.parent/"bigchanges/candidate"],input=packet))
    if staged()[1]!=rows or any(working(p)!=v for p,v in seen.items()) or snapshot(directory)!=before:
        raise ValueError("changed observations")
    return output


if __name__=="__main__":
    flags = ["--literal-pathspecs","status","--porcelain=v1","-z","--untracked-files=no","--no-renames","--"]
    if sys.argv[1:8]!=flags or len(sys.argv)<9:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(status([os.fsencode(x) for x in sys.argv[8:]]))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
