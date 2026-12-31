"""Install a fresh index from a bounded loose tree without touching worktree files."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from listtree.cli import listing
from treefiles.cli import joined
from indexinstall.install import install
from looseread.read import read


def files(directory, oid):
    result = []
    visits = 0

    def walk(tree, prefix):
        nonlocal visits
        visits += 1
        if visits > 128:
            raise ValueError("tree visit limit")
        rows = listing(directory, tree)
        if prefix and not rows:
            raise ValueError("empty subtree")
        for row in rows.split(b"\0")[:-1]:
            meta, name = row.split(b"\t",1)
            mode, kind, target = meta.split()
            path = joined(prefix, name)
            if (mode,kind) == (b"040000",b"tree"):
                walk(target, path[:-1])
            elif (mode,kind) == (b"100644",b"blob"):
                if len(result) >= 128:
                    raise ValueError("file limit")
                if read(directory/"objects",target)[0] != b"blob":
                    raise ValueError("wrong type")
                result.append((target,path[:-1]))
            else:
                raise ValueError("unsupported entry")

    walk(oid, b"")
    return result


def listing_packet(rows):
    return len(rows).to_bytes(2,"big")+b"".join(
        bytes([len(i)])+len(p).to_bytes(2,"big")+i+p for i,p in rows)


def index_packet(rows):
    return b"".join(bytes.fromhex(i.decode("ascii"))+len(p).to_bytes(2,"big")+p
                    for i,p in rows)


def populate(directory, oid):
    rows = files(directory,oid)
    packet = index_packet(rows)
    subprocess.run([HERE/"candidate"],input=listing_packet(rows)+packet,check=True)
    install(directory,None,packet)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "read-tree":
        sys.exit(2)
    try:
        populate(Path(".git"),os.fsencode(sys.argv[2]))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
