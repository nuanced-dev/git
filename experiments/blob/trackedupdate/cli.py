"""Stage tracked changes under one literal directory in a private synthetic v2 index."""
import os
from pathlib import Path
import zlib
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from bigindex.cli import encode, owns, LOCK
from bigcached.cli import staged
from recursivediff.cli import source


from largewrite.cli import write

from bigadd.cli import read_file, read


def batch(prefix,drops,requests,work,old,mid,new):
    packet = len(prefix).to_bytes(2,"big")+prefix
    packet += b"".join(source(rows) for rows in (drops,requests,work,old,mid,new))
    subprocess.run([HERE/"candidate"],input=packet,check=True)


def observe(path):
    try:
        return read_file(".",path)
    except FileNotFoundError as error:
        if error.filename not in path.split(b"/") or os.path.lexists(path):
            raise
        return None


def propose(before,prefix):
    entries,_ = staged()
    old = [(p,bytes.fromhex(h.decode("ascii"))) for p,h in entries.items()]
    if encode(old)!=before:
        raise ValueError("noncanonical index")
    paths = [p for p,_ in old if p.startswith(prefix+b"/")]
    if not 1<=len(paths)<=128:
        raise ValueError("expected 1 to 128 tracked descendants")
    files = {p:observe(p) for p in paths}
    new = []
    for i in range(0,len(old),128):
        rows = old[i:i+128]
        drops = [(p,h) for p,h in rows if p in files and files[p] is None]
        mid = [(p,h) for p,h in rows if p not in files or files[p] is not None]
        requests = [(p,h) for p,h in mid if p in files]
        work = [(p,files[p][1]) for p,_ in requests]
        proposed = [(p,files[p][1] if p in files else h) for p,h in mid]
        batch(prefix,drops,requests,work,rows,mid,proposed)
        new.extend(proposed)
    return encode(new),files


def add(prefix):
    prefix = prefix.removesuffix(b"/")
    if any(part in (b"",b".",b"..",b".git") for part in prefix.split(b"/")):
        raise ValueError("expected canonical directory")
    directory = os.open(".git",os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fd = os.open(LOCK,os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600,dir_fd=directory)
        identity = None
        try:
            with os.fdopen(fd,"wb") as lock:
                identity = os.fstat(fd)
                before = read(directory,"index")
                after,files = propose(before,prefix)
                for observation in files.values():
                    if observation is None:
                        continue
                    body,oid = observation
                    if write(Path(".git/objects"),body)!=oid.hex().encode("ascii"):
                        raise ValueError("inconsistent object ID")
                lock.write(after)
                lock.flush()
                os.fsync(fd)
            if read(directory,"index")!=before or read(directory,LOCK)!=after or not owns(directory,identity):
                raise OSError("index or lock changed")
            if any(observe(p)!=value for p,value in files.items()):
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
    if len(sys.argv)!=6 or sys.argv[1:5]!=["--literal-pathspecs","add","-u","--"]:
        sys.exit(2)
    try:
        add(os.fsencode(sys.argv[5]))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
