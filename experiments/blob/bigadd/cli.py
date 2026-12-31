"""Stage one tracked regular file in a private synthetic v2 index."""
import os
from pathlib import Path
import hashlib
import zlib
import stat
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from bigindex.cli import encode, owns, LOCK, LIMIT
from bigcached.cli import staged
from recursivediff.cli import source


from largewrite.cli import write

DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def kernel(packet):
    return subprocess.run([HERE.parent/"largeadd/candidate"],input=packet,check=True,
                          stdout=subprocess.PIPE).stdout


def read_file(root, path):
    kernel(b"\0"+path)
    parts = path.split(b"/")
    parent = os.open(root, DIR)
    try:
        for part in parts[:-1]:
            child = os.open(part, DIR, dir_fd=parent)
            os.close(parent)
            parent = child
            try:
                os.stat(b".git", dir_fd=parent, follow_symlinks=False)
            except FileNotFoundError:
                continue
            raise ValueError("nested repository")
        flags = os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW
        fd = os.open(parts[-1],flags,dir_fd=parent)
        with os.fdopen(fd,"rb") as f:
            before = os.fstat(fd)
            if not stat.S_ISREG(before.st_mode):
                raise ValueError("not a regular file")
            mode = 0o100755 if before.st_mode & 0o111 else 0o100644
            body = f.read(100000)
            after = os.fstat(fd)
            if (before.st_size != len(body) or before.st_mtime_ns != after.st_mtime_ns
                    or before.st_ctime_ns != after.st_ctime_ns):
                raise ValueError("oversized or changing file")
    finally:
        os.close(parent)
    frame = kernel(b"\1"+mode.to_bytes(4,"big")+len(path).to_bytes(2,"big")+path+body)
    return body,hashlib.sha1(frame).digest()


def batch(path,oid,body,old,new):
    packet = oid+len(path).to_bytes(2,"big")+path+source(old)+source(new)
    packet += (0o100644).to_bytes(4,"big")+body
    frame = subprocess.check_output([HERE/"candidate"],input=packet)
    if hashlib.sha1(frame).digest()!=oid:
        raise ValueError("frame digest")


def read(directory,name):
    fd = os.open(name,os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,dir_fd=directory)
    with os.fdopen(fd,"rb") as f:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_size > LIMIT:
            raise ValueError("index profile")
        return f.read(LIMIT+1)


def propose(before,path,oid,body):
    entries,_ = staged()
    if path not in entries:
        raise ValueError("untracked")
    old = [(p,bytes.fromhex(h.decode("ascii"))) for p,h in entries.items()]
    if encode(old)!=before:
        raise ValueError("noncanonical index")
    new = [(p,oid if p==path else h) for p,h in old]
    for i in range(0,len(old),128):
        batch(path,oid,body,old[i:i+128],new[i:i+128])
    return encode(new)


def add(path):
    directory = os.open(".git",os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fd = os.open(LOCK,os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600,dir_fd=directory)
        identity = None
        try:
            with os.fdopen(fd,"wb") as lock:
                identity = os.fstat(fd)
                before = read(directory,"index")
                body,oid = read_file(".",path)
                after = propose(before,path,oid,body)
                if write(Path(".git/objects"),body)!=oid.hex().encode("ascii"):
                    raise ValueError("inconsistent object ID")
                lock.write(after)
                lock.flush()
                os.fsync(fd)
            if read(directory,"index")!=before or read(directory,LOCK)!=after or not owns(directory,identity):
                raise OSError("index or lock changed")
            if read_file(".",path)!=(body,oid):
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
    if len(sys.argv)!=5 or sys.argv[1:4]!=["--literal-pathspecs","add","--"]:
        sys.exit(2)
    try:
        add(os.fsencode(sys.argv[4]))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
