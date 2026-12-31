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
from pastrestore.cli import batch, files
from bigadd.cli import read
from rootrestore.cli import audit
from statrestore.cli import records


def verify(prefix,triples):
    packet = len(prefix).to_bytes(2,"big")+prefix+b"".join(len(b).to_bytes(2,"big")+b for row in triples for b in row)
    subprocess.run([HERE/"candidate"],input=packet,check=True)


def propose(before,prefix,depth):
    entries,_ = staged()
    old = [(p,bytes.fromhex(h.decode("ascii"))) for p,h in entries.items()]
    tree = files(Path(".git"),depth)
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
    rows = result
    old,_ = records(before,entries)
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
    verify(prefix,triples)
    body = fresh[:12]+b"".join(out for _,_,out in triples)
    after = body+hashlib.sha1(body).digest()
    audit(rows,after)
    return after


def restore(prefix,depth):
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
                after = propose(before,prefix,depth)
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
    if len(sys.argv)!=7 or sys.argv[1:4]!=["--literal-pathspecs","restore","--staged"] or sys.argv[5]!="--":
        sys.exit(2)
    match = re.fullmatch(r"--source=HEAD~(0|[1-9][0-9]?)",sys.argv[4])
    if not match:
        sys.exit(128)
    try:
        restore(os.fsencode(sys.argv[6]),int(match[1]))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
