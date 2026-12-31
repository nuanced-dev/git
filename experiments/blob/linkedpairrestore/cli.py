"""Unstage two tracked edits in a stable private linked worktree."""
import os, hashlib
from pathlib import Path
import zlib
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from bigindex.cli import encode, owns, LOCK
from linkedadd.cli import destinations, staged
from linkedtree.cli import root
from treepath.cli import resolve
from recursivediff.cli import source
from bigadd.cli import read
from rootrestore.cli import audit
from statrestore.cli import records


def verify(prefix,triples):
    packet = len(prefix).to_bytes(2,"big")+prefix+b"".join(len(b).to_bytes(2,"big")+b for row in triples for b in row)
    subprocess.run([HERE.parent/"statfile/candidate"],input=packet,check=True)


def packet(fields,old,mid,new):
    header = b"".join(len(f).to_bytes(2,"big")+f for f in fields)
    return header+source(old)+source(mid)+source(new)


def propose(admin,before,paths,line):
    entries,_ = staged()
    p,q = paths
    if p>=q or any(name not in entries for name in paths):
        raise ValueError("expected two distinct tracked files")
    fields = [line]
    ids = []
    for name in paths:
        request = line[:-1]+b":"+name
        folder,oid = resolve(admin.parent.parent/"objects",request)
        if folder:
            raise ValueError("expected blob")
        fields.extend((name,request,oid))
        ids.append(bytes.fromhex(oid.decode("ascii")))
    old = [(name,bytes.fromhex(h.decode("ascii"))) for name,h in entries.items()]
    mid = [(name,ids[0] if name==p else h) for name,h in old]
    new = [(name,ids[1] if name==q else h) for name,h in mid]
    for start in range(0,len(old),128):
        rows = slice(start,start+128)
        data = packet(fields,old[rows],mid[rows],new[rows])
        subprocess.run([HERE/"candidate"],input=data,check=True)
    intermediate = materialize(admin,before,entries,p,mid)
    return materialize(admin,intermediate,entries,q,new)


def materialize(admin,before,entries,prefix,rows):
    old,_ = records(before,entries)
    fresh = encode(rows)
    targets,_ = records(fresh,[p for p,_ in rows])
    triples = []
    timestamp = (admin/"index").stat().st_mtime_ns
    for p,h in rows:
        original = old.get(p,b"")
        target = targets[p]
        selected = target
        if original and original[40:60]==h:
            mtime = int.from_bytes(original[8:12],"big")*10**9+int.from_bytes(original[12:16],"big")
            if mtime>=timestamp:
                raise ValueError("ambiguous cached timestamp")
            selected = original
        triples.append((original,target,selected))
    verify(prefix,triples)
    body = fresh[:12]+b"".join(out for _,_,out in triples)
    after = body+hashlib.sha1(body).digest()
    audit(rows,after)
    return after


def restore(path):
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
                line = root()
                after = propose(admin,before,path,line)
                lock.write(after)
                lock.flush()
                os.fsync(fd)
            if read(directory,"index")!=before or read(directory,LOCK)!=after or not owns(directory,identity):
                raise OSError("index or lock changed")
            if root()!=line:
                raise OSError("linked root changed")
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
    if len(sys.argv)!=7 or sys.argv[1:5]!=["--literal-pathspecs","restore","--staged","--"]:
        sys.exit(2)
    try:
        restore(sorted(map(os.fsencode,sys.argv[5:])))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
