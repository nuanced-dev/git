"""Whole-tree first-parent diff for stable private loose repositories."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from listtree.cli import listing
from ancestor.history import history
from commitlink.resolve import resolve
from looseread.read import read
from trackedpaths.paths import merge
from treefiles.cli import joined


def files(directory, oid):
    result = {}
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
                if path in result or read(directory/"objects",target)[0] != b"blob":
                    raise ValueError("invalid blob entry")
                result[path] = target
            else:
                raise ValueError("unsupported entry")

    walk(oid, b"")
    return result


def row(a,b,path):
    code = 0 if a == b else 65 if not a else 68 if not b else 77
    return bytes([len(a),len(b),code])+len(path).to_bytes(2,"big")+a+b+path


def source(entries):
    return bytes([len(entries)])+b"".join(
        oid+(len(key)-1).to_bytes(2,"big")+key[:-1] for key,oid in entries.items())


def diff(directory,selector):
    def snapshot(rev):
        commit = history(directory,rev)[:-1]
        tree,_,_ = resolve(directory/"objects",commit,"^{tree}")
        return files(directory,tree)

    old,new = snapshot(selector),snapshot("HEAD~0")
    packet = bytearray(source(old)+source(new))
    paths = merge(b"".join(old),b"".join(new))
    for path in paths.split(b"\0")[:-1]:
        key = path+b"\0"
        packet.extend(row(old.get(key,b""),new.get(key,b""),path))
    return subprocess.run([HERE/"candidate"],input=packet,stdout=subprocess.PIPE,check=True).stdout


if __name__ == "__main__":
    if (len(sys.argv) != 7 or sys.argv[1:5] != ["diff","--name-status","-z","--no-renames"]
            or sys.argv[6] != "HEAD"):
        sys.exit(2)
    try:
        sys.stdout.buffer.write(diff(Path(".git"),sys.argv[5]))
    except (OSError,ValueError,zlib.error,subprocess.CalledProcessError):
        sys.exit(128)
