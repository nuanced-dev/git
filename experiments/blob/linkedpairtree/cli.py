"""Write the linked index and check two selected files in the resulting tree."""
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from linkedadd.cli import staged
from linkedwrite.cli import store, tree
from linkedattach.cli import packet
from treepath.cli import resolve

PATHS = (b"site/build.mjs",b"blob/recursivetree/main.rs")


def write(paths=PATHS):
    objects = store()
    entries,raw = staged()
    rows = dict(zip(entries,raw,strict=True))
    if len(paths)!=2 or any(path not in rows for path in paths) or paths[0]==paths[1]:
        raise ValueError("expected two distinct staged files")
    root = tree()
    line = root+b"\n"
    fields = [line]
    for path in paths:
        request = root+b":"+path
        folder,oid = resolve(objects,request)
        if folder:
            raise ValueError("expected regular file")
        fields.extend((path,request,oid,rows[path]))
    subprocess.run([HERE/"candidate"],input=packet(fields,b""),check=True)
    if store()!=objects or staged()[1]!=raw:
        raise ValueError("changed index or object directory")
    return line


if __name__=="__main__":
    if sys.argv[1:]!=["write-tree"]:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(write())
    except (OSError,ValueError,zlib.error,subprocess.CalledProcessError):
        sys.exit(128)
