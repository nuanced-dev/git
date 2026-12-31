"""Replace one entry and remove another from a shared branch in a stable private linked worktree."""
import os
from pathlib import Path
import zlib
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from bigindex.cli import owns, LOCK
from linkedadd.cli import destinations, staged
from linkedreftree.cli import resolve as root
from linkedattach.cli import packet as fields
from linkedcached.cli import files
from recursivediff.cli import source
from bigadd.cli import read
from linkedrefpair.cli import materialize


def propose(admin,before,paths,line,branch):
    entries,_ = staged()
    first,second = paths
    if first==second or first not in entries or second not in entries:
        raise ValueError("expected distinct staged paths")
    tree = files(admin.parent.parent/"objects",line[:-1])
    if first not in tree or any(p.startswith(second+b"/") or second.startswith(p+b"/") for p in tree):
        raise ValueError("missing replacement or directory conflict")
    header = [branch,line]
    for path,oid in ((first,tree[first]),(second,entries[second])):
        header.extend((branch+b":"+path,path,line[:-1]+b":"+path,oid))

    def binary(items):
        return [(p,bytes.fromhex(h.decode("ascii"))) for p,h in items.items()]

    snapshot = binary(tree)
    old = binary(entries)
    mid = binary({**entries,first:tree[first]})
    rows = []
    for i in range(0,max(len(old),len(snapshot)),128):
        group = mid[i:i+128]
        kept = [(p,h) for p,h in group if p!=second]
        batch = bytes([len(group)-len(kept)])+source(snapshot[i:i+128])
        batch += source(old[i:i+128])+source(group)+source(kept)
        subprocess.run([HERE/"candidate"],input=fields(header,batch),check=True)
        rows.extend(kept)
    if len(rows)+1!=len(old):
        raise ValueError("expected one removal")
    intermediate = materialize(admin,before,entries,first,mid)
    return materialize(admin,intermediate,entries,second,rows)


def restore(path,branch):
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
                line = root(branch)
                after = propose(admin,before,path,line,branch)
                lock.write(after)
                lock.flush()
                os.fsync(fd)
            if read(directory,"index")!=before or read(directory,LOCK)!=after or not owns(directory,identity):
                raise OSError("index or lock changed")
            if root(branch)!=line:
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
    if (len(sys.argv)!=8 or sys.argv[1:4]!=["--literal-pathspecs","restore","--staged"]
            or not sys.argv[4].startswith("--source=") or sys.argv[5]!="--"):
        sys.exit(2)
    try:
        restore(tuple(map(os.fsencode,sys.argv[6:])),os.fsencode(sys.argv[4][9:]))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
