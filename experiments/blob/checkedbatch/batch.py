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


def rows(entries):
    result = []
    while entries:
        if len(entries) < 22:
            raise ValueError("short entry")
        end = 22+int.from_bytes(entries[20:22],"big")
        if end > len(entries):
            raise ValueError("short path")
        result.append((entries[22:end],entries[:20]))
        entries = entries[end:]
    return result


def packet(items):
    return len(items).to_bytes(2,"big")+b"".join(
        bytes([len(i)])+len(p).to_bytes(2,"big")+i+p for p,i in items)


def publish(gitdir, expected, paths, observations, proposal):
    request = [(p,b"") for p in paths]
    before = rows(snapshot(expected))
    run("checkedbatch",packet(request)+packet(before)+packet(observations)+packet(rows(proposal)))
    return install(gitdir,expected,proposal)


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
    observations = []
    for path,field in zip(paths,fields):
        body = worktree(root,path)
        if body is None:
            observations.append((path,b""))
            entries = run("stagepath",field+entries)
            continue
        frame = kernel(b"\1"+(0o100644).to_bytes(4,"big")+field+body)
        oid = hashlib.sha1(frame).digest()
        if not any(oid) or write(gitdir/"objects",body) != oid.hex().encode():
            raise ValueError("invalid blob ID")
        observations.append((path,oid))
        entries = run("indexupdate",oid+field+entries)
    return publish(gitdir,expected,paths,observations,entries)


if __name__ == "__main__":
    if sys.argv[1:3] != ["add","--"]:
        sys.exit(2)
    try:
        batch(".", [os.fsencode(p) for p in sys.argv[3:]])
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(128)
