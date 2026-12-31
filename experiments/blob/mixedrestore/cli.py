"""Unstage new files and restore tracked index rows from attached HEAD in a private synthetic v2 index."""
import os
from pathlib import Path
import zlib
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from bigindex.cli import encode, owns, LOCK
from bigcached.cli import staged
from recursivediff.cli import source, files, snapshot
from bigadd.cli import read


def batch(drops,requests,head,old,mid,new):
    packet = b"".join(source(rows) for rows in (drops,requests,head,old,mid,new))
    subprocess.run([HERE/"candidate"],input=packet,check=True)


def propose(before,paths):
    entries,_ = staged()
    if not paths <= entries.keys():
        raise ValueError("not in index")
    old = [(p,bytes.fromhex(h.decode("ascii"))) for p,h in entries.items()]
    if encode(old)!=before:
        raise ValueError("noncanonical index")
    tree = files(Path(".git"),0)
    removed = paths-tree.keys()
    replacements = {p:bytes.fromhex(tree[p].decode("ascii")) for p in paths-removed}
    new = []
    checked = []
    for i in range(0,len(old),128):
        rows = old[i:i+128]
        drops = [(p,h) for p,h in rows if p in removed]
        mid = [(p,h) for p,h in rows if p not in removed]
        requests = [(p,h) for p,h in mid if p in paths]
        head = [(p,replacements[p]) for p,_ in requests]
        proposed = [(p,replacements.get(p,h)) for p,h in mid]
        batch(drops,requests,head,rows,mid,proposed)
        checked.extend(p for p,_ in drops+requests)
        new.extend(proposed)
    if sorted(checked)!=sorted(paths):
        raise ValueError("incomplete request")
    return encode(new)


def restore(paths):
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
                tip = snapshot(Path(".git"))
                after = propose(before,set(paths))
                lock.write(after)
                lock.flush()
                os.fsync(fd)
            if read(directory,"index")!=before or read(directory,LOCK)!=after or not owns(directory,identity):
                raise OSError("index or lock changed")
            if snapshot(Path(".git"))!=tip:
                raise OSError("HEAD changed")
            os.replace(LOCK,"index",src_dir_fd=directory,dst_dir_fd=directory)
            identity = None
            os.fsync(directory)
        finally:
            if identity is not None and owns(directory,identity):
                os.unlink(LOCK,dir_fd=directory)
    finally:
        os.close(directory)


if __name__=="__main__":
    if len(sys.argv)<6 or sys.argv[1:5]!=["--literal-pathspecs","restore","--staged","--"]:
        sys.exit(2)
    try:
        restore([os.fsencode(p) for p in sys.argv[5:]])
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
