"""Restore tracked index rows from a first-parent source in a private synthetic v2 index."""
import os, re, hashlib
from pathlib import Path
import zlib
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from bigindex.cli import encode, owns, LOCK
from bigcached.cli import staged
from recursivediff.cli import source, snapshot
from ancestorpath.cli import packet
from looseread.read import load
from bigadd.cli import read


def batch(prefix,*groups):
    packet = len(prefix).to_bytes(2,"big")+prefix+b"".join(source(rows) for rows in groups)
    subprocess.run([HERE.parent/"dirrestore/candidate"],input=packet,check=True)


def files(directory,depth):
    before = snapshot(directory)
    objects = directory/"objects"
    history = packet(objects,*before,depth)
    claim = subprocess.check_output([HERE.parent/"ancestorpath/candidate"],input=history)
    root = subprocess.check_output([HERE/"candidate"],input=bytes([depth])+claim+history)
    output = bytearray()
    remaining = 4096

    def walk(oid,prefix,level):
        nonlocal remaining
        if not remaining or level>16 or len(prefix)>4095 or not re.fullmatch(b"[0-9a-f]{40}",oid):
            raise ValueError("unsupported traversal")
        remaining -= 1
        name = oid[:2]+b"/"+oid[2:]
        raw = load(objects,name)
        digest = hashlib.sha1(raw).hexdigest().encode()
        request = len(prefix).to_bytes(2,"big")+prefix+oid+name+digest+raw
        child.stdin.write(len(request).to_bytes(4,"big")+request)
        child.stdin.flush()
        size = child.stdout.read(4)
        if len(size)!=4:
            raise ValueError("invalid tree")
        n = int.from_bytes(size,"big")
        if n>357*4404:
            raise ValueError("oversized response")
        data = child.stdout.read(n)
        if len(data)!=n or (data and data[-1]!=0):
            raise ValueError("short response")
        for row in data.split(b"\0")[:-1]:
            if row.startswith(b"040000 tree "):
                walk(row[12:52],row[53:]+b"/",level+1)
            elif row.startswith(b"100644 blob ") and len(output)+len(row)+1<=16777216:
                output.extend(row+b"\0")
            else:
                raise ValueError("unsupported row")

    with subprocess.Popen([HERE.parent/"recursivetree/candidate"],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as child:
        walk(root,b"",1)
        child.stdin.close()
        if child.wait():
            raise ValueError("tree reader failed")
    if snapshot(directory)!=before:
        raise ValueError("changed branch")

    result = {}
    prev = b""
    for line in bytes(output).split(b"\0")[:-1]:
        path = line[53:]
        if not prev < path or len(path)>4094:
            raise ValueError("unsupported listing")
        result[path] = line[12:52]
        prev = path
    return result


def propose(before,prefix,depth):
    entries,_ = staged()
    old = [(p,bytes.fromhex(h.decode("ascii"))) for p,h in entries.items()]
    if encode(old)!=before:
        raise ValueError("noncanonical index")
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
    return encode(result)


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
