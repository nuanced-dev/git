"""Stage one tracked regular file in a private linked Git v2 index."""
import os
import re
from pathlib import Path
import hashlib
import zlib
import stat
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from bigindex.cli import encode, owns, LOCK
from linkedstage.cli import listing, regular
from statadd.cli import verify, read_file
from bigadd.cli import batch, read
from rootrestore.cli import audit
from statrestore.cli import records

from largewrite.cli import write

def destinations():
    root = Path.cwd()
    if not re.fullmatch("[a-z][a-z0-9-]{0,62}",root.name) or root.name=="repo":
        raise ValueError("unexpected worktree name")
    admin = root.parent
    for component in ("repo",".git","worktrees",root.name):
        admin /= component
        if not stat.S_ISDIR(admin.lstat().st_mode):
            raise ValueError("unexpected administrative directory")
    marker = root/".git"
    fields = (regular(marker),regular(admin/"gitdir"),os.fsencode(admin),os.fsencode(marker),
              regular(admin/"commondir",6),os.fsencode(admin/"index"))
    packet = b"".join(len(x).to_bytes(2,"big")+x for x in fields)
    subprocess.run([HERE/"candidate"],input=packet+os.fsencode(admin/LOCK),check=True)
    return admin


def staged():
    data = listing()
    entries = {}
    raw = []
    prev = b""
    for line in data.split(b"\0")[:-1]:
        p = line[50:]
        if not prev < p:
            raise ValueError("unordered index")
        entries[p] = line[7:47]
        raw.append(line+b"\0")
        prev = p
    if b"".join(raw)!=data:
        raise ValueError("truncated rows")
    return entries,raw


def propose(admin,before,path,oid,data,observed):
    entries,_ = staged()
    if path not in entries:
        raise ValueError("untracked")
    old = [(p,bytes.fromhex(h.decode("ascii"))) for p,h in entries.items()]
    prior,_ = records(before,entries)
    new = [(p,oid if p==path else h) for p,h in old]
    for i in range(0,len(old),128):
        batch(path,oid,data,old[i:i+128],new[i:i+128])
    canonical = encode(new)
    fresh,_ = records(canonical,entries)
    timestamp = (admin/"index").stat().st_mtime_ns
    triples = []
    for p in entries:
        row = prior[p]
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
                body,oid,observed = read_file(".",path)
                after = propose(admin,before,path,oid,body,observed)
                if write(admin.parent.parent/"objects",body)!=oid.hex().encode("ascii"):
                    raise ValueError("inconsistent object ID")
                lock.write(after)
                lock.flush()
                os.fsync(fd)
            if read(directory,"index")!=before or read(directory,LOCK)!=after or not owns(directory,identity):
                raise OSError("index or lock changed")
            if read_file(".",path)!=(body,oid,observed):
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
    if len(sys.argv)!=5 or sys.argv[1:4]!=["--literal-pathspecs","add","--"]:
        sys.exit(2)
    try:
        add(os.fsencode(sys.argv[4]))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
