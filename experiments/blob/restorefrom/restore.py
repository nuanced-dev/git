"""Restore a literal staged path from a stable first-parent ancestor."""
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
from checkedbatch.batch import rows, packet, run
from indexinstall.install import read_index, install
from indexremove.remove import unchanged, DIR
from indexupdate.update import snapshot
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


def restore(directory, path, selector):
    if b":" in selector:
        raise ValueError("invalid selector")
    request = selector+b":"+path
    parsed = run("ancestorfile",request)
    if parsed[1:] != path:
        raise ValueError("path mismatch")
    distance = parsed[0]
    if len(path) > 4094:
        raise ValueError("oversized path")
    field = len(path).to_bytes(2,"big")+path
    run("stagebatch",field)
    fd = os.open(directory,DIR)
    try:
        expected = read_index(fd)
    finally:
        os.close(fd)
    before = snapshot(expected)
    old = rows(before)
    commit = history(directory,"HEAD~"+str(distance))[:-1]
    source = prior(directory,path,commit)
    if source is None:
        if path not in dict(old):
            return 1
        oid = b""
        proposal = run("stagepath",field+before)
    else:
        if read(directory/"objects",source)[0] != b"blob":
            raise ValueError("expected ancestor blob")
        oid = bytes.fromhex(source.decode("ascii"))
        proposal = run("indexupdate",oid+field+before)
    binding = bytes([distance])+len(request).to_bytes(2,"big")+request
    run("restorefrom",binding+packet(old)+packet([(path,oid)])+packet(rows(proposal)))
    if proposal == before:
        unchanged(directory,expected)
    else:
        install(directory,expected,proposal)
    return 0


if __name__ == "__main__":
    if (len(sys.argv) != 7 or sys.argv[1:3] != ["--literal-pathspecs","restore"]
            or not sys.argv[3].startswith("--source=") or sys.argv[4:6] != ["--staged","--"]):
        sys.exit(2)
    try:
        sys.exit(restore(Path(".git"),os.fsencode(sys.argv[-1]),os.fsencode(sys.argv[3][9:])))
    except (OSError, ValueError, zlib.error, subprocess.CalledProcessError):
        sys.exit(128)
