"""Compare one literal path in a stable pair of loose commits."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from ancestor.history import history
from commitlink.resolve import resolve
from listtree.cli import listing
from looseread.read import read


def prior(directory, path, commit):
    tree, _, _ = resolve(directory / "objects", commit, "^{tree}")
    parts = path.split(b"/")
    for i, part in enumerate(parts):
        rows = listing(directory, tree)
        for row in rows.split(b"\0")[:-1]:
            meta, name = row.split(b"\t", 1)
            if name != part:
                continue
            mode, kind, oid = meta.split()
            if i == len(parts)-1:
                if mode != b"100644":
                    raise ValueError("directory query")
                return oid
            if kind != b"tree":
                return None
            tree = oid
            break
        else:
            return None


def render(a,b,path):
    packet = bytes([len(a),len(b)])+a+b+path
    return subprocess.run([HERE/"candidate"],input=packet,stdout=subprocess.PIPE,check=True).stdout


def diff(directory,selector,path):
    render(b"",b"",path)
    old = history(directory,selector)[:-1]
    new = history(directory,"HEAD~0")[:-1]
    a = prior(directory,path,old) or b""
    b = prior(directory,path,new) or b""
    for oid in {a,b}:
        if oid and read(directory/"objects",oid)[0] != b"blob":
            raise ValueError("expected blob")
    return render(a,b,path)


if __name__ == "__main__":
    flags = ["--literal-pathspecs","diff","--name-status","-z","--no-renames"]
    if len(sys.argv) != 10 or sys.argv[1:6] != flags or sys.argv[7:9] != ["HEAD","--"]:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(diff(Path(".git"),sys.argv[6],os.fsencode(sys.argv[-1])))
    except (OSError,ValueError,zlib.error,subprocess.CalledProcessError):
        sys.exit(128)
