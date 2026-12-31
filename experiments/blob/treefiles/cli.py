"""Read a bounded tree recursively. No worktree or index access."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from listtree.cli import listing


def joined(parent, name):
    packet = len(parent).to_bytes(2,"big")+parent+name
    return subprocess.run([HERE/"candidate"], input=packet,
                          stdout=subprocess.PIPE, check=True).stdout


def files(directory, oid):
    result = []
    visits = 0

    def walk(tree, prefix):
        nonlocal visits
        visits += 1
        if visits > 128:
            raise ValueError("tree visit limit")
        rows = listing(directory, tree)
        for row in rows.split(b"\0")[:-1]:
            meta, name = row.split(b"\t",1)
            mode, kind, target = meta.split()
            path = joined(prefix, name)
            if (mode,kind) == (b"040000",b"tree"):
                walk(target, path[:-1])
            elif (mode,kind) == (b"100644",b"blob"):
                if len(result) >= 128:
                    raise ValueError("file limit")
                result.append(path)
            else:
                raise ValueError("unsupported entry")

    walk(oid, b"")
    return b"".join(result)


if __name__ == "__main__":
    if len(sys.argv) != 7 or sys.argv[1] != "--git-dir" or sys.argv[3:6] != ["ls-tree","-rz","--name-only"]:
        sys.exit(2)
    try:
        output = files(sys.argv[2],os.fsencode(sys.argv[6]))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(2)
    sys.stdout.buffer.write(output)
