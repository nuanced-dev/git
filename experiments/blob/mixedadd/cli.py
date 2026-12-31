"""Stage new and tracked regular files in a private synthetic v2 index."""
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


def batch(edits,adds,old,mid,new):
    packet = b"".join(source(rows) for rows in (edits,adds,old,mid,new))
    subprocess.run([HERE/"candidate"],input=packet,check=True)


def propose(before,files):
    entries,_ = staged()
    old = [(p,bytes.fromhex(h.decode("ascii"))) for p,h in entries.items()]
    if encode(old)!=before:
        raise ValueError("noncanonical index")
    requested = {p:oid for p,(_,oid) in files.items()}
    new = sorted((dict(old) | requested).items())
    encoded = encode(new)
    pos = 0
    checked = []
    for i in range(0,len(new),128):
        rows = new[i:i+128]
        targets = [(p,requested[p]) for p,_ in rows if p in requested]
        edits = [(p,h) for p,h in targets if p in entries]
        adds = [(p,h) for p,h in targets if p not in entries]
        mid = [(p,h) for p,h in rows if p in entries]
        end = pos+len(mid)
        batch(edits,adds,old[pos:end],mid,rows)
        checked.extend(targets)
        pos = end
    if pos!=len(old) or checked!=sorted(requested.items()):
        raise ValueError("incomplete input")
    return encoded


def add(paths):
    if not 1<=len(paths)<=128 or len(set(paths))!=len(paths):
        raise ValueError("expected distinct paths")
    directory = os.open(".git",os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fd = os.open(LOCK,os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600,dir_fd=directory)
        identity = None
        try:
            with os.fdopen(fd,"wb") as lock:
                identity = os.fstat(fd)
                before = read(directory,"index")
                files = {p:read_file(".",p) for p in paths}
                after = propose(before,files)
                for body,oid in files.values():
                    if write(Path(".git/objects"),body)!=oid.hex().encode("ascii"):
                        raise ValueError("inconsistent object ID")
                lock.write(after)
                lock.flush()
                os.fsync(fd)
            if read(directory,"index")!=before or read(directory,LOCK)!=after or not owns(directory,identity):
                raise OSError("index or lock changed")
            if any(read_file(".",p)!=value for p,value in files.items()):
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
    if len(sys.argv)<5 or sys.argv[1:4]!=["--literal-pathspecs","add","--"]:
        sys.exit(2)
    try:
        add([os.fsencode(p) for p in sys.argv[4:]])
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
