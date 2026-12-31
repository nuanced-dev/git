"""Stage a bounded set of literal paths in a private SHA-1 repository."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from stagepath.stage import DIR, worktree
from addfile.add import kernel
from indexinstall.install import install, read_index
from indexupdate.update import snapshot
from loosewrite.write import write


def run(package, packet):
    return subprocess.run([HERE.parent/package/"candidate"], input=packet,
                          stdout=subprocess.PIPE, check=True).stdout


def batch(root, paths):
    paths = tuple(paths)
    if len(paths) > 16 or any(len(p) > 4094 for p in paths):
        raise ValueError("request too large")
    fields = [len(p).to_bytes(2,"big")+p for p in paths]
    run("stagebatch",b"".join(fields))
    gitdir = Path(root)/".git"
    directory = os.open(gitdir, DIR)
    try:
        expected = read_index(directory)
    finally:
        os.close(directory)
    entries = snapshot(expected)
    for path,field in zip(paths,fields):
        body = worktree(root,path)
        if body is None:
            entries = run("stagepath",field+entries)
            continue
        frame = kernel(b"\1"+(0o100644).to_bytes(4,"big")+field+body)
        oid = hashlib.sha1(frame).digest()
        if not any(oid) or write(gitdir/"objects",body) != oid.hex().encode():
            raise ValueError("invalid blob ID")
        entries = run("indexupdate",oid+field+entries)
    return install(gitdir,expected,entries)


if __name__ == "__main__":
    if sys.argv[1:3] != ["add","--"]:
        sys.exit(2)
    try:
        batch(".", [os.fsencode(p) for p in sys.argv[3:]])
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(128)
