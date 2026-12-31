"""Stage new and tracked regular files in a private Git v2 index."""
import os
from pathlib import Path
import zlib
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from bigindex.cli import encode, owns, LOCK
from bigcached.cli import staged
import hashlib
from mixedadd.cli import batch
from rootrestore.cli import audit
from statrestore.cli import records


from largewrite.cli import write

from statadd.cli import read_file, read


def verify(rows):
    packet = b"".join(len(b).to_bytes(2,"big")+b for row in rows for b in row)
    subprocess.run([HERE/"candidate"],input=packet,check=True)


def propose(before,files):
    entries,_ = staged()
    old = [(p,bytes.fromhex(h.decode("ascii"))) for p,h in entries.items()]
    prior,_ = records(before,entries)
    names = entries.keys() | files.keys()
    for path in names:
        if any(path[:i] in names for i,b in enumerate(path) if b==47):
            raise ValueError("file and directory collision")
    requested = {p:oid for p,(_,oid,_) in files.items()}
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
    fresh,_ = records(encoded,[p for p,_ in new])
    timestamp = Path(".git/index").stat().st_mtime_ns
    checks = []
    for p,_ in new:
        row = prior.get(p,b"")
        if p in files:
            observed = files[p][2]
            checks.append((p,observed,row,fresh[p],observed+fresh[p][40:]))
        else:
            cached = int.from_bytes(row[8:12],"big")*10**9+int.from_bytes(row[12:16],"big")
            if cached>=timestamp:
                raise ValueError("ambiguous cached timestamp")
            checks.append((b"",b"",row,fresh[p],row))
    verify(checks)
    body = encoded[:12]+b"".join(row[-1] for row in checks)
    after = body+hashlib.sha1(body).digest()
    audit(new,after)
    return after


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
                for body,oid,_ in files.values():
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
