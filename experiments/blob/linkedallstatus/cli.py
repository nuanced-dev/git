"""Report tracked changes and untracked files beneath one literal linked directory."""
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from linkedfiles.cli import select


from linkedothers.cli import scan
from linkedaddedstatus.cli import status, root, listing
import zlib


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
    if sys.argv[1:-1]!=["--literal-pathspecs","status","--porcelain=v1","-z","--untracked-files=all","--no-renames","--"]:
        sys.exit(2)
    try:
        query = os.fsencode(sys.argv[-1])
        snapshot = root(),listing()
        unknown = others(query)
        changes = status(query)
        if snapshot!=(root(),listing()):
            raise ValueError("changed checkout")
        sys.stdout.buffer.write(changes+unknown)
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
