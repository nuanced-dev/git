"""Preflight the complete staged export before creating a fresh output root."""
from contextlib import ExitStack
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from checkoutfile.export import DIR, prepare
from indexfile.verify import load
from indexsnapshot.snapshot import project
from looseread.read import read


def rows(data):
    while data:
        if len(data) < 22:
            raise ValueError("short index row")
        end = 22+int.from_bytes(data[20:22],"big")
        if end > len(data):
            raise ValueError("short path")
        yield data[:20],data[22:end]
        data = data[end:]


def packet(entries):
    return len(entries).to_bytes(2,"big")+b"".join(
        bytes([len(i)])+len(p).to_bytes(2,"big")+i+p for i,p in entries)


def plan():
    entries = list(rows(project(load(".git"))))
    outputs = []
    for oid,path in entries:
        kind,body = read(Path(".git/objects"),oid.hex().encode("ascii"))
        if kind != b"blob":
            raise ValueError("expected staged blob")
        dst,data = prepare(path,body)
        outputs.append((oid,dst,data))
    targets = [(oid,dst) for oid,dst,_ in outputs]
    subprocess.run([HERE/"candidate"],input=packet(entries)+packet(targets),check=True)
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
    if sys.argv[1:] != ["checkout-index","--prefix=out/","--all"]:
        sys.exit(2)
    try:
        export()
    except (OSError,ValueError,zlib.error,subprocess.CalledProcessError):
        sys.exit(1)
