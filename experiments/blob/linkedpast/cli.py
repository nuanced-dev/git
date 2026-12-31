"""Restore one historical index entry in a stable private linked worktree."""
import os, hashlib, re
from pathlib import Path
import zlib
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from bigindex.cli import encode, owns, LOCK
from linkedadd.cli import destinations, staged
from linkedhead.cli import resolve as head
from linkedancestor.cli import packet
from treepath.cli import resolve
from recursivediff.cli import source
from bigadd.cli import read
from rootrestore.cli import audit
from statrestore.cli import records


def root(depth):
    initial = head()
    chain = packet(Path.cwd().parent/"repo/.git/objects",initial,depth)
    chosen = subprocess.check_output([HERE.parent/"linkedancestor/candidate"],input=chain)
    target = subprocess.check_output([HERE.parent/"linkedhistory/candidate"],input=chosen+chain)
    data = bytes([depth])+target+chosen+chain
    return initial,subprocess.check_output([HERE/"candidate"],input=data)


def verify(prefix,triples):
    packet = len(prefix).to_bytes(2,"big")+prefix+b"".join(len(b).to_bytes(2,"big")+b for row in triples for b in row)
    subprocess.run([HERE.parent/"statfile/candidate"],input=packet,check=True)


def propose(admin,before,prefix,line):
    entries,_ = staged()
    if prefix not in entries:
        raise ValueError("expected tracked file")
    request = line[:-1]+b":"+prefix
    folder,oid = resolve(admin.parent.parent/"objects",request)
    if folder:
        raise ValueError("expected blob")
    old = [(p,bytes.fromhex(h.decode("ascii"))) for p,h in entries.items()]
    rows = [(p,bytes.fromhex(oid.decode("ascii")) if p==prefix else h) for p,h in old]
    packet = line+oid+len(prefix).to_bytes(2,"big")+prefix+request
    for i in range(0,len(rows),128):
        batch = source(old[i:i+128])+source(rows[i:i+128])
        subprocess.run([HERE.parent/"linkedrestore/candidate"],input=packet+batch,check=True)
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


def restore(path,depth):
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
                initial,line = root(depth)
                after = propose(admin,before,path,line)
                lock.write(after)
                lock.flush()
                os.fsync(fd)
            if read(directory,"index")!=before or read(directory,LOCK)!=after or not owns(directory,identity):
                raise OSError("index or lock changed")
            if root(depth)!=(initial,line):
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
    if len(sys.argv)!=7 or sys.argv[1:4]!=["--literal-pathspecs","restore","--staged"] or sys.argv[5]!="--":
        sys.exit(2)
    match = re.fullmatch(r"--source=HEAD~([0-9]{1,2})",sys.argv[4])
    if not match or not 1<=len(os.fsencode(sys.argv[6]))<=4096:
        sys.exit(128)
    try:
        restore(os.fsencode(sys.argv[6]),int(match[1]))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
