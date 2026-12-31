"""Remove a tracked path only from the index in a private synthetic v2 index."""
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from bigindex.cli import encode, owns, LOCK
from bigcached.cli import staged
from recursivediff.cli import source
from bigadd.cli import read


def batch(path,oid,count,old,new):
    packet = oid+len(path).to_bytes(2,"big")+path+source(old)+source(new)+bytes([count])
    subprocess.run([HERE/"candidate"],input=packet,check=True)


def propose(before,path):
    entries,_ = staged()
    if path not in entries:
        raise ValueError("untracked path")
    oid = bytes.fromhex(entries[path].decode("ascii"))
    old = [(p,bytes.fromhex(h.decode("ascii"))) for p,h in entries.items()]
    if encode(old)!=before:
        raise ValueError("noncanonical index")
    new = []
    removed = 0
    for i in range(0,len(old),128):
        group = old[i:i+128]
        kept = [(p,h) for p,h in group if p!=path]
        count = len(group)-len(kept)
        batch(path,oid,count,group,kept)
        removed += count
        new.extend(kept)
    if removed!=1:
        raise ValueError("expected one removal")
    return encode(new)


def remove(path):
    directory = os.open(".git",os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fd = os.open(LOCK,os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600,dir_fd=directory)
        identity = None
        try:
            with os.fdopen(fd,"wb") as lock:
                identity = os.fstat(fd)
                before = read(directory,"index")
                after = propose(before,path)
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
    if len(sys.argv)!=5 or sys.argv[1:4]!=["update-index","--force-remove","--"]:
        sys.exit(2)
    try:
        remove(os.fsencode(sys.argv[4]))
    except (OSError,ValueError,subprocess.CalledProcessError):
        sys.exit(128)
