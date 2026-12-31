"""Replace a tracked stage-zero ID in a private Git v2 index."""
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from bigindex.cli import encode, owns, LOCK
from bigcached.cli import staged


import hashlib
from bigreplace.cli import batch, read
from statrestore.cli import records
from rootrestore.cli import audit


def verify(prefix,triples):
    packet = len(prefix).to_bytes(2,"big")+prefix+b"".join(len(b).to_bytes(2,"big")+b for row in triples for b in row)
    subprocess.run([HERE/"candidate"],input=packet,check=True)


def propose(before,path,oid):
    entries,_ = staged()
    if path not in entries:
        raise ValueError("untracked")
    old = [(p,bytes.fromhex(h.decode("ascii"))) for p,h in entries.items()]
    prior,_ = records(before,entries)
    new = [(p,oid if p==path else h) for p,h in old]
    for i in range(0,len(old),128):
        batch(path,oid,old[i:i+128],new[i:i+128])
    canonical = encode(new)
    fresh,_ = records(canonical,entries)
    timestamp = Path(".git/index").stat().st_mtime_ns
    triples = []
    for p in entries:
        row = prior[p]
        if p!=path:
            cached = int.from_bytes(row[8:12],"big")*10**9+int.from_bytes(row[12:16],"big")
            if cached>=timestamp:
                raise ValueError("ambiguous cached timestamp")
        triples.append((row,fresh[p],fresh[p] if p==path else row))
    verify(path,triples)
    body = canonical[:12]+b"".join(out for _,_,out in triples)
    after = body+hashlib.sha1(body).digest()
    audit(new,after)
    return after


def replace(path,oid):
    directory = os.open(".git",os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fd = os.open(LOCK,os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600,dir_fd=directory)
        identity = None
        try:
            with os.fdopen(fd,"wb") as lock:
                identity = os.fstat(fd)
                before = read(directory,"index")
                after = propose(before,path,oid)
                lock.write(after)
                lock.flush()
                os.fsync(fd)
            if read(directory,"index")!=before or read(directory,LOCK)!=after or not owns(directory,identity):
                raise OSError("index or lock changed")
            os.replace(LOCK,"index",src_dir_fd=directory,dst_dir_fd=directory)
            identity = None
            os.fsync(directory)
        finally:
            if identity is not None and owns(directory,identity):
                os.unlink(LOCK,dir_fd=directory)
    finally:
        os.close(directory)


if __name__=="__main__":
    if len(sys.argv)!=4 or sys.argv[1:3]!=["update-index","--cacheinfo"]:
        sys.exit(2)
    try:
        mode,h,p = os.fsencode(sys.argv[3]).split(b",",2)
        if mode!=b"100644" or not re.fullmatch(b"[0-9a-f]{40}",h) or h==b"0"*40:
            raise ValueError("cacheinfo")
        replace(p,bytes.fromhex(h.decode("ascii")))
    except (OSError,ValueError,subprocess.CalledProcessError):
        sys.exit(128)
