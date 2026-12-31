"""Stage one new or tracked regular file in a private synthetic v2 index."""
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
from recursivediff.cli import source
from largewrite.cli import write
from bigadd.cli import read_file, read, propose as replace


def batch(path,oid,body,old,new):
    packet = oid+len(path).to_bytes(2,"big")+path+source(old)+source(new)
    packet += (0o100644).to_bytes(4,"big")+body
    frame = subprocess.check_output([HERE/"candidate"],input=packet)
    if hashlib.sha1(frame).digest()!=oid:
        raise ValueError("frame digest")


def propose(before,path,oid,body):
    entries,_ = staged()
    if path in entries:
        return replace(before,path,oid,body)
    old = [(p,bytes.fromhex(h.decode("ascii"))) for p,h in entries.items()]
    if encode(old)!=before:
        raise ValueError("noncanonical index")
    new = sorted(old+[(path,oid)])
    encoded = encode(new)
    pos = 0
    for i in range(0,len(new),128):
        group = new[i:i+128]
        end = pos+sum(p!=path for p,_ in group)
        batch(path,oid,body,old[pos:end],group)
        pos = end
    if pos!=len(old):
        raise ValueError("incomplete input")
    return encoded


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
                body,oid = read_file(".",path)
                after = propose(before,path,oid,body)
                if write(Path(".git/objects"),body)!=oid.hex().encode("ascii"):
                    raise ValueError("inconsistent object ID")
                lock.write(after)
                lock.flush()
                os.fsync(fd)
            if read(directory,"index")!=before or read(directory,LOCK)!=after or not owns(directory,identity):
                raise OSError("index or lock changed")
            if read_file(".",path)!=(body,oid):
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
