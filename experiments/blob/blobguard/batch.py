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
from looseread.read import load, kernel as object_path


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


def guard(gitdir, captured, proposal):
    proposed = dict(rows(proposal))
    for path,body in captured.items():
        if body is None:
            if path in proposed:
                raise ValueError("deletion lost")
            continue
        if path not in proposed:
            raise ValueError("file lost")
        oid = proposed[path].hex().encode("ascii")
        name = object_path(b"\0"+oid)
        raw = load(gitdir/"objects",name)
        digest = hashlib.sha1(raw).hexdigest().encode("ascii")
        run("blobguard",oid+name+digest+len(raw).to_bytes(2,"big")+raw+body)


def publish(gitdir, expected, paths, observations, proposal, captured):
    request = [(p,b"") for p in paths]
    before = rows(snapshot(expected))
    run("checkedbatch",packet(request)+packet(before)+packet(observations)+packet(rows(proposal)))
    if tuple(captured) != paths:
        raise ValueError("incomplete capture")
    guard(gitdir,captured,proposal)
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
    captured = {}
    for path,field in zip(paths,fields):
        body = worktree(root,path)
        captured[path] = body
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
    return publish(gitdir,expected,paths,observations,entries,captured)


if __name__ == "__main__":
    if sys.argv[1:3] != ["add","--"]:
        sys.exit(2)
    try:
        batch(".", [os.fsencode(p) for p in sys.argv[3:]])
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(128)
