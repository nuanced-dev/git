"""Restore a literal staged path under a stable, committed HEAD."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from stagediff.diff import prior
from checkedbatch.batch import rows, packet, run
from indexinstall.install import read_index, install
from indexremove.remove import unchanged, DIR
from indexupdate.update import snapshot
from looseread.read import read


def restore(directory, path):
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
    source = prior(directory,path)
    if source is None:
        if path not in dict(old):
            return 1
        oid = b""
        proposal = run("stagepath",field+before)
    else:
        if read(directory/"objects",source)[0] != b"blob":
            raise ValueError("expected HEAD blob")
        oid = bytes.fromhex(source.decode("ascii"))
        proposal = run("indexupdate",oid+field+before)
    run("unstage",packet(old)+packet([(path,oid)])+packet(rows(proposal)))
    if proposal == before:
        unchanged(directory,expected)
    else:
        install(directory,expected,proposal)
    return 0


if __name__ == "__main__":
    if sys.argv[1:-1] != ["--literal-pathspecs","restore","--staged","--"]:
        sys.exit(2)
    try:
        sys.exit(restore(Path(".git"),os.fsencode(sys.argv[-1])))
    except (OSError, ValueError, zlib.error, subprocess.CalledProcessError):
        sys.exit(128)
