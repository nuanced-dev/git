"""Populate absent working files in a stable private linked checkout."""
from contextlib import ExitStack
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from linkedstage.cli import listing
from wideblob.cli import blob

DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def prepare(path,oid,row,body):
    packet = len(path).to_bytes(2,"big")+path+oid+row+body
    result = subprocess.check_output([HERE/"candidate"],input=packet)
    if len(result)!=len(path)+len(body):
        raise ValueError("short result")
    return result[:len(path)],result[len(path):]


def plan():
    raw = listing()
    if raw and not raw.endswith(b"\0"):
        raise ValueError("incomplete index listing")
    rows = [r+b"\0" for r in raw.split(b"\0")[:-1]]
    names = {r[50:-1] for r in rows}
    if len(names)!=len(rows):
        raise ValueError("duplicate index path")
    for path in names:
        parts = path.split(b"/")
        if any(x in (b"",b".",b"..",b".git") for x in parts):
            raise ValueError("unsafe path")
    preflight(names)
    outputs = []
    total = 0
    for row in rows:
        path,oid = row[50:-1],row[7:47]
        body = blob(Path.cwd().parent/"repo/.git/objects",oid)
        total += len(body)
        if total>64*1024*1024:
            raise ValueError("checkout exceeds 64 MiB")
        outputs.append(prepare(path,oid,row,body))
    if listing()!=raw:
        raise ValueError("changed index")
    preflight(names)
    return outputs


def parent(stack,parts,create):
    fd = os.open(".",DIR)
    stack.callback(os.close,fd)
    for part in parts[:-1]:
        try:
            child = os.open(part,DIR,dir_fd=fd)
        except FileNotFoundError:
            if not create:
                return None
            os.mkdir(part,0o700,dir_fd=fd)
            child = os.open(part,DIR,dir_fd=fd)
        stack.callback(os.close,child)
        fd = child
        try:
            os.stat(b".git",dir_fd=fd,follow_symlinks=False)
        except FileNotFoundError:
            continue
        raise ValueError("nested repository")
    return fd


def preflight(names):
    for dst in names:
        parts = dst.split(b"/")
        if any(b"/".join(parts[:i]) in names for i in range(1,len(parts))):
            raise ValueError("file-directory conflict")
        with ExitStack() as stack:
            fd = parent(stack,parts,False)
            if fd is None:
                continue
            try:
                os.stat(parts[-1],dir_fd=fd,follow_symlinks=False)
            except FileNotFoundError:
                continue
            raise FileExistsError("destination exists")


def export():
    for dst,body in plan():
        with ExitStack() as stack:
            parts = dst.split(b"/")
            fd = parent(stack,parts,True)
            file = os.open(parts[-1],os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,
                           0o644,dir_fd=fd)
            stack.callback(os.close,file)
            while body:
                n = os.write(file,body)
                if not n:
                    raise OSError("short write")
                body = body[n:]


if __name__ == "__main__":
    if sys.argv[1:] != ["checkout-index","-a"]:
        sys.exit(2)
    try:
        export()
    except (OSError,ValueError,zlib.error,subprocess.CalledProcessError):
        sys.exit(1)
