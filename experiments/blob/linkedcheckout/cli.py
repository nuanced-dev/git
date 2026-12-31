"""Preflight the complete staged export before creating a fresh output root."""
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
    n = 4+len(path)
    if len(result)!=n+len(body):
        raise ValueError("short result")
    return result[:n],result[n:]


def plan():
    raw = sys.stdin.buffer.read(128*4095+1)
    if not raw:
        return []
    if not raw.endswith(b"\0") or len(raw)>128*4095 or raw.count(b"\0")>128:
        raise ValueError("expected at most 128 terminated names")
    if os.path.lexists("out"):
        raise ValueError("output already exists")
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


def export():
    outputs = plan()
    created = set()
    for _,dst,body in outputs:
        with ExitStack() as stack:
            fd = os.open(".",DIR)
            stack.callback(os.close,fd)
            parts = dst.split(b"/")
            for i,part in enumerate(parts[:-1]):
                key = tuple(parts[:i+1])
                if key not in created:
                    os.mkdir(part,0o700,dir_fd=fd)
                    created.add(key)
                fd = os.open(part,DIR,dir_fd=fd)
                stack.callback(os.close,fd)
            file = os.open(parts[-1],os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,
                           0o600,dir_fd=fd)
            stack.callback(os.close,file)
            while body:
                n = os.write(file,body)
                if not n:
                    raise OSError("short write")
                body = body[n:]


if __name__ == "__main__":
    if sys.argv[1:] != ["checkout-index","--prefix=out/","-z","--stdin"]:
        sys.exit(2)
    try:
        export()
    except (OSError,ValueError,zlib.error,subprocess.CalledProcessError):
        sys.exit(1)
