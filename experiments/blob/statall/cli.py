"""Stage all changes under one literal directory in a private Git v2 index."""
import os, stat
from pathlib import Path
import zlib
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from bigindex.cli import encode, owns, LOCK
from bigcached.cli import staged
import hashlib
from trackedupdate.cli import batch
from mixedadd.cli import batch as insert
from rootrestore.cli import audit
from statrestore.cli import records


from largewrite.cli import write

from statadd.cli import read_file, read


def verify(prefix,rows):
    packet = len(prefix).to_bytes(2,"big")+prefix+b"".join(len(b).to_bytes(2,"big")+b for row in rows for b in row)
    subprocess.run([HERE/"candidate"],input=packet,check=True)


def observe(path):
    try:
        return read_file(".",path)
    except FileNotFoundError as error:
        if error.filename not in path.split(b"/") or os.path.lexists(path):
            raise
        return None


def discover(prefix):
    current = b"."
    for part in prefix.split(b"/"):
        current += b"/"+part
        if not stat.S_ISDIR(os.lstat(current).st_mode) or os.path.lexists(current+b"/.git"):
            raise ValueError("unsafe directory")
    pending = [prefix]
    names = set()
    count = 0
    while pending:
        with os.scandir(pending.pop()) as items:
            for item in items:
                count += 1
                if count>512 or item.name in (b".git",b".gitignore",b".gitattributes"):
                    raise ValueError("unsupported directory")
                if item.is_dir(follow_symlinks=False):
                    pending.append(item.path)
                elif item.is_file(follow_symlinks=False):
                    names.add(item.path)
                else:
                    raise ValueError("unsupported file")
    return names


def propose(before,prefix):
    entries,_ = staged()
    old = [(p,bytes.fromhex(h.decode("ascii"))) for p,h in entries.items()]
    prior,_ = records(before,entries)
    paths = [p for p,_ in old if p.startswith(prefix+b"/")]
    found = discover(prefix)
    paths = sorted(set(paths) | found)
    if not 1<=len(paths)<=128:
        raise ValueError("expected 1 to 128 descendants")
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
    if {p for p,v in files.items() if v is not None} != found:
        raise ValueError("directory changed")
    added = {p:files[p][1] for p in found if p not in entries}
    survivors = new
    new = sorted(survivors+list(added.items()))
    pos = 0
    for i in range(0,len(new),128):
        group = new[i:i+128]
        additions = [(p,added[p]) for p,_ in group if p in added]
        end = pos+len(group)-len(additions)
        kept = survivors[pos:end]
        insert([],additions,kept,kept,group)
        pos = end
    if pos!=len(survivors):
        raise ValueError("incomplete insertion")
    encoded = encode(new)
    fresh,_ = records(encoded,[p for p,_ in new])
    timestamp = Path(".git/index").stat().st_mtime_ns
    checks = []
    for p,_ in new:
        row = prior.get(p,b"")
        if p in files:
            observed = files[p][2]
            checks.append((observed,row,fresh[p],observed+fresh[p][40:]))
        else:
            cached = int.from_bytes(row[8:12],"big")*10**9+int.from_bytes(row[12:16],"big")
            if cached>=timestamp:
                raise ValueError("ambiguous cached timestamp")
            checks.append((b"",row,fresh[p],row))
    verify(prefix,checks)
    body = encoded[:12]+b"".join(row[-1] for row in checks)
    after = body+hashlib.sha1(body).digest()
    audit(new,after)
    return after,files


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
                    body,oid,_ = observation
                    if write(Path(".git/objects"),body)!=oid.hex().encode("ascii"):
                        raise ValueError("inconsistent object ID")
                lock.write(after)
                lock.flush()
                os.fsync(fd)
            if read(directory,"index")!=before or read(directory,LOCK)!=after or not owns(directory,identity):
                raise OSError("index or lock changed")
            if discover(prefix)!={p for p,v in files.items() if v is not None} or any(observe(p)!=value for p,value in files.items()):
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
    if len(sys.argv)!=6 or sys.argv[1:5]!=["--literal-pathspecs","add","-A","--"]:
        sys.exit(2)
    try:
        add(os.fsencode(sys.argv[5]))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
