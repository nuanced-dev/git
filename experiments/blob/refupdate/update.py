"""One conditional loose branch update in a private files-backend test repo."""
from pathlib import Path
import os
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from directref.branch import kernel, regular, commit

ZERO = b"0"*40
DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def absent(directory,name):
    try:
        os.stat(name,dir_fd=directory,follow_symlinks=False)
    except FileNotFoundError:
        return True
    return False


def owns(directory,name,identity):
    try:
        return os.path.samestat(identity,os.stat(name,dir_fd=directory,follow_symlinks=False))
    except FileNotFoundError:
        return False


def locked(directory,name,new,old):
    lock = name+b".lock"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    fd = os.open(lock,flags,0o600,dir_fd=directory)
    identity = None
    published = False
    try:
        with os.fdopen(fd,"wb",buffering=0):
            identity = os.fstat(fd)
            try:
                current = regular(directory,name,41)
            except FileNotFoundError:
                current = None
            expected = b"" if old == ZERO else old
            packet = (bytes([current is not None,bool(expected),len(name)])+
                      new+expected+name+(current or b""))
            result = subprocess.run([HERE/"candidate"],input=packet,capture_output=True)
            if result.returncode or result.stdout != new+b"\n":
                raise ValueError("stale or unsupported ref")
            if current == result.stdout:
                return
            remaining = memoryview(result.stdout)
            while remaining:
                n = os.write(fd,remaining)
                if n <= 0:
                    raise OSError("short write")
                remaining = remaining[n:]
            os.fsync(fd)
        if not owns(directory,lock,identity):
            raise OSError("lock replaced")
        os.replace(lock,name,src_dir_fd=directory,dst_dir_fd=directory)
        published = True
        os.fsync(directory)
    finally:
        if not published and identity is not None and owns(directory,lock,identity):
            os.unlink(lock,dir_fd=directory)


def update(gitdir,name,new,old):
    if len(old) != 40 or len(new) != 40 or new == ZERO:
        raise ValueError("expected explicit IDs")
    name = kernel(b"\2"+name)
    commit(gitdir,new+b"\n")
    directory = os.open(gitdir,DIR)
    try:
        if not absent(directory,b"packed-refs") or not absent(directory,b"logs"):
            raise ValueError("packed refs or logs outside profile")
        for component in (b"refs",b"heads"):
            child = os.open(component,DIR,dir_fd=directory)
            os.close(directory)
            directory = child
        locked(directory,name,new,old)
    finally:
        os.close(directory)


if __name__ == "__main__":
    if len(sys.argv) != 5 or sys.argv[1] != "update-ref" or not sys.argv[2].startswith("refs/heads/"):
        sys.exit(2)
    try:
        update(Path(".git"),os.fsencode(sys.argv[2][11:]),os.fsencode(sys.argv[3]),os.fsencode(sys.argv[4]))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
