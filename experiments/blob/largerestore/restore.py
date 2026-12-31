"""Restore a literal staged path from a stable first-parent ancestor."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from ancestorpath.cli import lookup, snapshot as refs
from largeblob.cli import load
from looseread.read import kernel
from indexinstall.install import read_index, install
from indexremove.remove import unchanged, DIR
from indexupdate.update import snapshot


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
    observed = refs(directory)
    source = lookup(directory,path,False,distance)[:-1]
    name = kernel(b"\0"+source)
    raw = load(directory/"objects",name)
    digest = hashlib.sha1(raw).hexdigest().encode("ascii")
    oid = bytes.fromhex(source.decode("ascii"))
    proposal = run("indexupdate",oid+field+before)
    binding = bytes([distance])+len(request).to_bytes(2,"big")+request
    run("largerestore",binding+packet(old)+packet([(path,oid)])+packet(rows(proposal))
        +name+digest+raw)
    if refs(directory)!=observed:
        raise ValueError("changed HEAD")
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
