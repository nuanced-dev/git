"""Restore tracked index rows from a first-parent source in a private Git v2 index."""
import os, re, hashlib
from pathlib import Path
import zlib
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from bigindex.cli import encode, owns, LOCK
from bigcached.cli import staged
from recursivediff.cli import snapshot
from pastrestore.cli import files
from bigadd.cli import read


from rootrestore.cli import audit


def records(data,paths):
    offset = 12
    result = {}
    for p in paths:
        end = offset+(62+len(p)+8)//8*8
        result[p] = data[offset:end]
        offset = end
    extra = data[offset:-20]
    if extra and (len(extra)<8 or extra[:4]!=b"TREE" or int.from_bytes(extra[4:8],"big")!=len(extra)-8):
        raise ValueError("unsupported extension")
    return result,extra


def verify(triples):
    packet = b"".join(len(b).to_bytes(2,"big")+b for row in triples for b in row)
    subprocess.run([HERE/"candidate"],input=packet,check=True)


def propose(before,depth):
    entries,_ = staged()
    old,_ = records(before,entries)
    rows = [(p,bytes.fromhex(h.decode())) for p,h in files(Path(".git"),depth).items()]
    fresh = encode(rows)
    targets,_ = records(fresh,[p for p,_ in rows])
    triples = []
    timestamp = Path(".git/index").stat().st_mtime_ns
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
    verify(triples)
    body = fresh[:12]+b"".join(out for _,_,out in triples)
    after = body+hashlib.sha1(body).digest()
    audit(rows,after)
    return after


def restore(depth):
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
                after = propose(before,depth)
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
    if len(sys.argv)!=7 or sys.argv[1:4]!=["--literal-pathspecs","restore","--staged"] or sys.argv[5:]!=["--","."]:
        sys.exit(2)
    match = re.fullmatch(r"--source=HEAD~(0|[1-9][0-9]?)",sys.argv[4])
    if not match:
        sys.exit(128)
    try:
        restore(int(match[1]))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
