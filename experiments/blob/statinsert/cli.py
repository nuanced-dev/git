"""Stage one new or tracked regular file in a private Git v2 index."""
import os
from pathlib import Path
import hashlib
import zlib
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from bigindex.cli import encode, owns, LOCK
from bigcached.cli import staged
from biginsert.cli import batch
from rootrestore.cli import audit
from statrestore.cli import records
from largewrite.cli import write
from statadd.cli import read_file, read, propose as replace


def verify(prefix,observed,triples):
    packet = len(prefix).to_bytes(2,"big")+prefix+len(observed).to_bytes(2,"big")+observed+b"".join(len(b).to_bytes(2,"big")+b for row in triples for b in row)
    subprocess.run([HERE/"candidate"],input=packet,check=True)


def propose(before,path,oid,body,observed):
    entries,_ = staged()
    if path in entries:
        return replace(before,path,oid,body,observed)
    old = [(p,bytes.fromhex(h.decode("ascii"))) for p,h in entries.items()]
    if any(p.startswith(path+b"/") or path.startswith(p+b"/") for p in entries):
        raise ValueError("file and directory collision")
    prior,_ = records(before,entries)
    new = sorted(old+[(path,oid)])
    canonical = encode(new)
    pos = 0
    for i in range(0,len(new),128):
        group = new[i:i+128]
        end = pos+sum(p!=path for p,_ in group)
        batch(path,oid,body,old[pos:end],group)
        pos = end
    if pos!=len(old):
        raise ValueError("incomplete input")
    fresh,_ = records(canonical,[p for p,_ in new])
    timestamp = Path(".git/index").stat().st_mtime_ns
    triples = []
    for p,_ in new:
        row = prior.get(p,b"")
        if p!=path:
            cached = int.from_bytes(row[8:12],"big")*10**9+int.from_bytes(row[12:16],"big")
            if cached>=timestamp:
                raise ValueError("ambiguous cached timestamp")
        triples.append((row,fresh[p],observed+fresh[p][40:] if p==path else row))
    verify(path,observed,triples)
    body = canonical[:12]+b"".join(out for _,_,out in triples)
    after = body+hashlib.sha1(body).digest()
    audit(new,after)
    return after


def add(path):
    directory = os.open(".git",os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fd = os.open(LOCK,os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600,dir_fd=directory)
        identity = None
        try:
            with os.fdopen(fd,"wb") as lock:
                identity = os.fstat(fd)
                before = read(directory,"index")
                body,oid,observed = read_file(".",path)
                after = propose(before,path,oid,body,observed)
                if write(Path(".git/objects"),body)!=oid.hex().encode("ascii"):
                    raise ValueError("inconsistent object ID")
                lock.write(after)
                lock.flush()
                os.fsync(fd)
            if read(directory,"index")!=before or read(directory,LOCK)!=after or not owns(directory,identity):
                raise OSError("index or lock changed")
            if read_file(".",path)!=(body,oid,observed):
                raise OSError("working file changed")
            os.replace(LOCK,"index",src_dir_fd=directory,dst_dir_fd=directory)
            identity = None
            os.fsync(directory)
        finally:
            if identity is not None and owns(directory,identity):
                os.unlink(LOCK,dir_fd=directory)
    finally:
        os.close(directory)


if __name__=="__main__":
    if len(sys.argv)!=5 or sys.argv[1:4]!=["--literal-pathspecs","add","--"]:
        sys.exit(2)
    try:
        add(os.fsencode(sys.argv[4]))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
