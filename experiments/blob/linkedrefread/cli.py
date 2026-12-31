"""Populate a missing private linked index from a shared branch."""
import os, hashlib
from pathlib import Path
import zlib
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from bigindex.cli import encode, absent, owns, LOCK
from linkedadd.cli import destinations
from recursivediff.cli import source
from linkedcached.cli import files
from linkedreftree.cli import resolve
from linkedrefcached.cli import fields
from bigadd.cli import read


def audit(request,line,oid,rows,index):
    body = index[:-20]
    if hashlib.sha1(body).digest()!=index[-20:] or body[:12]!=b"DIRC"+(2).to_bytes(4,"big")+len(rows).to_bytes(4,"big"):
        raise ValueError("invalid index envelope")
    offset = 12
    for start in range(0,max(1,len(rows)),128):
        batch = rows[start:start+128]
        end = offset+sum((62+len(p)+8)//8*8 for p,_ in batch)
        subprocess.run([HERE/"candidate"],input=fields(request,request[11:])+line+oid+source(batch)+body[offset:end],check=True)
        offset = end
    if offset!=len(body):
        raise ValueError("unexpected record length")
    listing = subprocess.check_output([HERE.parent/"bigstage/candidate"],input=body)
    if listing!=b"".join(b"100644 "+h.hex().encode()+b" 0\t"+p+b"\0" for p,h in rows):
        raise ValueError("decoded index mismatch")


def install(request):
    gitdir = destinations()
    directory = os.open(gitdir, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fd = os.open(LOCK, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600, dir_fd=directory)
        identity = None
        try:
            with os.fdopen(fd, "wb", buffering=0) as lock:
                identity = os.fstat(fd)
                absent(directory)
                line = resolve(request)
                oid = line[:-1]
                rows = files(gitdir.parent.parent/"objects",oid)
                entries = [(p,bytes.fromhex(h.decode("ascii"))) for p,h in rows.items()]
                proposed = encode(entries)
                audit(request,line,oid,entries,proposed)
                remaining = memoryview(proposed)
                while remaining:
                    n = os.write(fd, remaining)
                    if n <= 0:
                        raise OSError("short index write")
                    remaining = remaining[n:]
                os.fsync(fd)
            if destinations()!=gitdir or not os.path.samestat(gitdir.stat(),os.fstat(directory)):
                raise OSError("linked directory changed")
            if resolve(request)!=line or read(directory,LOCK)!=proposed or not owns(directory,identity):
                raise OSError("lock or source tree changed")
            os.link(LOCK,"index",src_dir_fd=directory,dst_dir_fd=directory,follow_symlinks=False)
        finally:
            if identity is not None and owns(directory, identity):
                os.unlink(LOCK, dir_fd=directory)
        os.fsync(directory)
    finally:
        os.close(directory)


if __name__=="__main__":
    if len(sys.argv)!=3 or sys.argv[1]!="read-tree":
        sys.exit(2)
    try:
        install(os.fsencode(sys.argv[2]))
    except (OSError,ValueError,zlib.error,subprocess.CalledProcessError):
        sys.exit(128)
