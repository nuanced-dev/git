"""Stage two tracked regular files in a private linked Git v2 index."""
import os
from pathlib import Path
import hashlib
import zlib
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from bigindex.cli import encode, owns, LOCK
from statadd.cli import verify, read_file
from bigadd.cli import batch, read
from rootrestore.cli import audit
from statrestore.cli import records

from largewrite.cli import write

from linkedadd.cli import destinations, staged
from recursivediff.cli import source


def packet(p,i,q,j,old,mid,new):
    header = b"".join(len(v).to_bytes(2,"big")+v for v in (p,i,q,j))
    return header+source(old)+source(mid)+source(new)


def propose(admin,before,paths,inputs):
    entries,_ = staged()
    p,q = paths
    if p>=q or any(path not in entries for path in paths):
        raise ValueError("expected distinct tracked paths")
    (a,i,u),(b,j,v) = inputs
    old = [(name,bytes.fromhex(h.decode("ascii"))) for name,h in entries.items()]
    mid = [(name,i if name==p else h) for name,h in old]
    new = [(name,j if name==q else h) for name,h in mid]
    for start in range(0,len(old),128):
        rows = slice(start,start+128)
        batch(p,i,a,old[rows],mid[rows])
        batch(q,j,b,mid[rows],new[rows])
        data = packet(p,i,q,j,old[rows],mid[rows],new[rows])
        subprocess.run([HERE/"candidate"],input=data,check=True)
    prior,_ = records(before,entries)
    timestamp = (admin/"index").stat().st_mtime_ns
    for name,row in prior.items():
        cached = int.from_bytes(row[8:12],"big")*10**9+int.from_bytes(row[12:16],"big")
        if name not in paths and cached>=timestamp:
            raise ValueError("ambiguous cached timestamp")
    intermediate = materialize(entries,before,p,u,mid)
    return materialize(entries,intermediate,q,v,new)


def materialize(entries,before,path,observed,new):
    prior,_ = records(before,entries)
    canonical = encode(new)
    fresh,_ = records(canonical,entries)
    triples = [(row,fresh[p],observed+fresh[p][40:] if p==path else row)
               for p,row in prior.items()]
    verify(path,observed,triples)
    body = canonical[:12]+b"".join(out for _,_,out in triples)
    after = body+hashlib.sha1(body).digest()
    audit(new,after)
    return after


def add(paths):
    admin = destinations()
    directory = os.open(admin,os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fd = os.open(LOCK,os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600,dir_fd=directory)
        identity = None
        try:
            with os.fdopen(fd,"wb") as lock:
                identity = os.fstat(fd)
                before = read(directory,"index")
                inputs = [read_file(".",path) for path in paths]
                after = propose(admin,before,paths,inputs)
                for body,oid,_ in inputs:
                    if write(admin.parent.parent/"objects",body)!=oid.hex().encode("ascii"):
                        raise ValueError("inconsistent object ID")
                lock.write(after)
                lock.flush()
                os.fsync(fd)
            if read(directory,"index")!=before or read(directory,LOCK)!=after or not owns(directory,identity):
                raise OSError("index or lock changed")
            if [read_file(".",path) for path in paths]!=inputs:
                raise OSError("working file changed")
            if destinations()!=admin or not os.path.samestat(admin.stat(),os.fstat(directory)):
                raise OSError("worktree changed")
            os.replace(LOCK,"index",src_dir_fd=directory,dst_dir_fd=directory)
            identity = None
            os.fsync(directory)
        finally:
            if identity is not None and owns(directory,identity):
                os.unlink(LOCK,dir_fd=directory)
    finally:
        os.close(directory)


if __name__=="__main__":
    if len(sys.argv)!=6 or sys.argv[1:4]!=["--literal-pathspecs","add","--"]:
        sys.exit(2)
    try:
        add(sorted(map(os.fsencode,sys.argv[4:])))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
