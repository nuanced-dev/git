"""Unstage an entry absent from a shared branch in a stable private linked worktree."""
import os, hashlib
from pathlib import Path
import zlib
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from bigindex.cli import encode, owns, LOCK
from linkedadd.cli import destinations, staged
from linkedreftree.cli import resolve as root
from linkedattach.cli import packet as fields
from linkedcached.cli import files
from recursivediff.cli import source
from bigadd.cli import read
from rootrestore.cli import audit
from statrestore.cli import records


def verify(prefix,triples):
    packet = len(prefix).to_bytes(2,"big")+prefix+b"".join(len(b).to_bytes(2,"big")+b for row in triples for b in row)
    subprocess.run([HERE.parent/"statfile/candidate"],input=packet,check=True)


def propose(admin,before,prefix,line,branch):
    entries,_ = staged()
    if prefix not in entries:
        raise ValueError("expected a staged entry")
    request = line[:-1]+b":"+prefix
    oid = entries[prefix]
    tree = files(admin.parent.parent/"objects",line[:-1])
    if any(p.startswith(prefix+b"/") or prefix.startswith(p+b"/") for p in tree):
        raise ValueError("directory conflict")
    def binary(items):
        return [(p,bytes.fromhex(h.decode("ascii"))) for p,h in items.items()]
    snapshot = binary(tree)
    prior = binary(entries)
    rows = []
    packet = fields((branch+b":"+prefix,branch),line+oid+len(prefix).to_bytes(2,"big")+prefix+request)
    for i in range(0,max(len(prior),len(snapshot)),128):
        group = prior[i:i+128]
        kept = [(p,h) for p,h in group if p!=prefix]
        batch = bytes([len(group)-len(kept)])+source(snapshot[i:i+128])+source(group)+source(kept)
        subprocess.run([HERE/"candidate"],input=packet+batch,check=True)
        rows.extend(kept)
    if len(rows)+1!=len(prior):
        raise ValueError("expected one removal")
    old,_ = records(before,entries)
    fresh = encode(rows)
    targets,_ = records(fresh,[p for p,_ in rows])
    triples = []
    timestamp = (admin/"index").stat().st_mtime_ns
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
    if (len(sys.argv)!=7 or sys.argv[1:4]!=["--literal-pathspecs","restore","--staged"]
            or not sys.argv[4].startswith("--source=") or sys.argv[5]!="--"):
        sys.exit(2)
    try:
        restore(os.fsencode(sys.argv[6]),os.fsencode(sys.argv[4][9:]))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
