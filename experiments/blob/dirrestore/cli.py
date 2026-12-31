"""Restore tracked index rows from attached HEAD in a private synthetic v2 index."""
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


def batch(prefix,*groups):
    packet = len(prefix).to_bytes(2,"big")+prefix+b"".join(source(rows) for rows in groups)
    subprocess.run([HERE/"candidate"],input=packet,check=True)


def propose(before,prefix):
    entries,_ = staged()
    old = [(p,bytes.fromhex(h.decode("ascii"))) for p,h in entries.items()]
    if encode(old)!=before:
        raise ValueError("noncanonical index")
    tree = files(Path(".git"),0)
    prior = dict(old)
    keys = sorted(prior.keys() | tree.keys())
    paths = {p for p in keys if p.startswith(prefix+b"/")}
    if not paths or prefix in prior or prefix in tree:
        raise ValueError("expected one tracked directory")
    original = {p:bytes.fromhex(h.decode("ascii")) for p,h in tree.items()}
    target = {p:original[p] for p in paths if p in tree}
    result = []
    checked = []
    for i in range(0,len(keys),128):
        window = keys[i:i+128]
        rows = [(p,prior[p]) for p in window if p in prior]
        drops = [(p,h) for p,h in rows if p in paths and p not in tree]
        kept = [(p,h) for p,h in rows if p not in paths or p in tree]
        requests = [(p,h) for p,h in kept if p in paths]
        head = [(p,target[p]) for p,_ in requests]
        adds = [(p,target[p]) for p in window if p in target and p not in prior]
        mid = [(p,target.get(p,h)) for p,h in kept]
        new = sorted(mid+adds)
        baseline = [(p,original[p]) for p in window if p in original]
        selected = [(p,h) for p,h in baseline if p in paths]
        batch(prefix,baseline,selected,drops,adds,requests,head,rows,kept,mid,new)
        result.extend(new)
        checked.extend(p for p,_ in drops+requests+adds)
    if sorted(checked)!=sorted(paths):
        raise ValueError("incomplete request")
    return encode(result)


def restore(prefix):
    prefix = prefix.removesuffix(b"/")
    if len(prefix)>4094 or any(part in (b"",b".",b"..",b".git") for part in prefix.split(b"/")):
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
                tip = snapshot(Path(".git"))
                after = propose(before,prefix)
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
    if len(sys.argv)!=6 or sys.argv[1:5]!=["--literal-pathspecs","restore","--staged","--"]:
        sys.exit(2)
    try:
        restore(os.fsencode(sys.argv[5]))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
