"""Default write-tree for stable private SHA-1 stores with loose objects."""
from pathlib import Path
import stat
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from bigtree.cli import staged, group, level


def observe(objects,oid):
    if len(oid)!=40 or any(c not in b"0123456789abcdef" for c in oid):
        raise ValueError("invalid ID")
    path = oid[:2]+b"/"+oid[2:]
    obj = objects/path.decode("ascii")
    try:
        if stat.S_ISDIR(obj.parent.lstat().st_mode) and stat.S_ISREG(obj.lstat().st_mode):
            return path
    except FileNotFoundError:
        pass
    return bytes(41)


def tree():
    entries,raw = staged()
    objects = Path(".git/objects")
    if not stat.S_ISDIR(objects.lstat().st_mode):
        raise ValueError("object directory")
    ids = list(entries.values())
    for start in range(0,len(ids),128):
        packet = b"".join(x+observe(objects,x) for x in ids[start:start+128])
        subprocess.run([HERE/"candidate"],input=packet,check=True)
    result = level(objects,group(entries))
    if staged()[1]!=raw:
        raise ValueError("index changed")
    return result


if __name__=="__main__":
    if sys.argv[1:]!=["write-tree"]:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(tree()+b"\n")
    except (OSError,ValueError,zlib.error,subprocess.CalledProcessError):
        sys.exit(128)
