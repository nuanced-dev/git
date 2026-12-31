"""Compare the present index to a fresh proposal in a stable private repository."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import zlib

from branchinstall.files import fields, observe, pairs, prepare, read, read_index, source, staged


def observed(gitdir):
    directory = os.open(gitdir, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        data = read_index(directory)
    finally:
        os.close(directory)
    if data is None:
        raise ValueError("missing index")
    return data


def collect(gitdir, branch, oid):
    root = Path(gitdir)/"objects"
    head, line = observe(gitdir,branch)
    installed = observed(gitdir)
    header, tree = source(root,oid)
    start, files, frame = prepare(root,tree)
    witnesses = b"".join(fields(*row) for row in read(root,files))
    checksum = hashlib.sha1(installed[:-20]).digest()
    data = (len(installed).to_bytes(4,"big")+checksum+installed+fields(head,line,branch)
            +header+start[40:]+pairs(files)+staged(files)+witnesses+frame)
    return data, (head,line), installed


def verify(gitdir, branch, oid):
    data, refs, installed = collect(gitdir,branch,oid)
    subprocess.run([Path(__file__).with_name("candidate")],input=data,check=True)
    if observed(gitdir) != installed or observe(gitdir,branch) != refs:
        raise ValueError("index or refs changed")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(2)
    try:
        verify(sys.argv[1],sys.argv[2].encode(),sys.argv[3].encode())
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
