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
from largeblob.cli import blob

DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def prepare(request,end,path,oid,row,body):
    packet = len(request).to_bytes(2,"big")+len(path).to_bytes(2,"big")
    packet += request+end+path+oid+row+body
    result = subprocess.check_output([HERE/"candidate"],input=packet)
    n = len(path)
    if len(result)!=n+len(body):
        raise ValueError("short result")
    return result[:n],result[n:]


def plan():
    raw = sys.stdin.buffer.read(128*4095+1)
    if not raw:
        return []
    if not raw.endswith(b"\0") or len(raw)>128*4095 or raw.count(b"\0")>128:
        raise ValueError("expected at most 128 terminated names")
    rows = listing()
    table = {r[50:]:r+b"\0" for r in rows.split(b"\0")[:-1]}
    if len(table)!=rows.count(b"\0"):
        raise ValueError("ambiguous index")
    seen = set()
    outputs = []
    start = 0
    while start<len(raw):
        end = raw.index(0,start)
        request = raw[start:end]
        if request in seen or request not in table:
            raise ValueError("duplicate or missing path")
        seen.add(request)
        row = table[request]
        path,oid = row[50:-1],row[7:47]
        body = blob(Path.cwd().parent/"repo/.git/objects",oid)
        dst,data = prepare(request,raw[end:end+1],path,oid,row,body)
        outputs.append((oid,dst,data))
        start = end+1
    if listing()!=rows:
        raise ValueError("changed index")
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


def export():
    outputs = plan()
    names = {dst for _,dst,_ in outputs}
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
    for _,dst,body in outputs:
        with ExitStack() as stack:
            parts = dst.split(b"/")
            fd = parent(stack,parts,True)
            file = os.open(parts[-1],os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,
                           0o600,dir_fd=fd)
            stack.callback(os.close,file)
            while body:
                n = os.write(file,body)
                if not n:
                    raise OSError("short write")
                body = body[n:]


if __name__ == "__main__":
    if sys.argv[1:] != ["checkout-index","-z","--stdin"]:
        sys.exit(2)
    try:
        export()
    except (OSError,ValueError,zlib.error,subprocess.CalledProcessError):
        sys.exit(1)
