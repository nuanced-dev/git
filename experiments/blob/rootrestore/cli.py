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
from pastrestore.cli import files
from bigadd.cli import read


def audit(rows,index):
    body = index[:-20]
    if hashlib.sha1(body).digest()!=index[-20:] or body[:12]!=b"DIRC"+(2).to_bytes(4,"big")+len(rows).to_bytes(4,"big"):
        raise ValueError("invalid index envelope")
    offset = 12
    for start in range(0,max(1,len(rows)),128):
        batch = rows[start:start+128]
        end = offset+sum((62+len(p)+8)//8*8 for p,_ in batch)
        subprocess.run([HERE/"candidate"],input=source(batch)+body[offset:end],check=True)
        offset = end
    if offset!=len(body):
        raise ValueError("unexpected record length")
    listing = subprocess.check_output([HERE.parent/"bigstage/candidate"],input=body)
    if listing!=b"".join(b"100644 "+h.hex().encode()+b" 0\t"+p+b"\0" for p,h in rows):
        raise ValueError("decoded index mismatch")


def propose(before,depth):
    entries,_ = staged()
    if encode([(p,bytes.fromhex(h.decode())) for p,h in entries.items()])!=before:
        raise ValueError("noncanonical index")
    rows = [(p,bytes.fromhex(h.decode())) for p,h in files(Path(".git"),depth).items()]
    after = encode(rows)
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
