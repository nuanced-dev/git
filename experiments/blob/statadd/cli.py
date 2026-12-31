"""Stage one tracked regular file in a private Git v2 index."""
import os
import struct
from pathlib import Path
import hashlib
import zlib
import stat
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from bigindex.cli import encode, owns, LOCK
from bigcached.cli import staged
from bigadd.cli import batch, read
from rootrestore.cli import audit
from statrestore.cli import records

from largewrite.cli import write

DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def kernel(packet):
    return subprocess.run([HERE.parent/"largeadd/candidate"],input=packet,check=True,
                          stdout=subprocess.PIPE).stdout


def read_file(root, path):
    kernel(b"\0"+path)
    parts = path.split(b"/")
    parent = os.open(root, DIR)
    try:
        for part in parts[:-1]:
            child = os.open(part, DIR, dir_fd=parent)
            os.close(parent)
            parent = child
            try:
                os.stat(b".git", dir_fd=parent, follow_symlinks=False)
            except FileNotFoundError:
                continue
            raise ValueError("nested repository")
        flags = os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW
        fd = os.open(parts[-1],flags,dir_fd=parent)
        with os.fdopen(fd,"rb") as f:
            before = os.fstat(fd)
            if not stat.S_ISREG(before.st_mode):
                raise ValueError("not a regular file")
            mode = 0o100755 if before.st_mode & 0o111 else 0o100644
            body = f.read(100000)
            after = os.fstat(fd)
            if (before.st_size != len(body) or before.st_mtime_ns != after.st_mtime_ns
                    or before.st_ctime_ns != after.st_ctime_ns):
                raise ValueError("oversized or changing file")
    finally:
        os.close(parent)
    frame = kernel(b"\1"+mode.to_bytes(4,"big")+len(path).to_bytes(2,"big")+path+body)
    fields = (*divmod(after.st_ctime_ns,10**9), *divmod(after.st_mtime_ns,10**9),
              after.st_dev, after.st_ino, mode, after.st_uid, after.st_gid, len(body))
    observed = struct.pack(">10I",*(v & 0xffffffff for v in fields))
    return body,hashlib.sha1(frame).digest(),observed


def verify(prefix,observed,triples):
    packet = len(prefix).to_bytes(2,"big")+prefix+len(observed).to_bytes(2,"big")+observed+b"".join(len(b).to_bytes(2,"big")+b for row in triples for b in row)
    subprocess.run([HERE/"candidate"],input=packet,check=True)


def propose(before,path,oid,data,observed):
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
    timestamp = Path(".git/index").stat().st_mtime_ns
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
