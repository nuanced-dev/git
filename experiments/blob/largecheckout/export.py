"""Export a single stage-zero file into a fresh private output tree."""
from contextlib import ExitStack
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from indexlookup.lookup import select
from indexfile.verify import load
from largeblob.cli import blob

DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def prepare(path, body):
    if len(path) > 4094:
        raise ValueError("path length")
    packet = len(path).to_bytes(2,"big")+path+body
    out = subprocess.run([HERE/"candidate"],input=packet,check=True,stdout=subprocess.PIPE).stdout
    if out != b"out/"+path+body:
        raise ValueError("packet mismatch")
    return out[:4+len(path)],out[4+len(path):]


def export(path):
    prepare(path,b"")
    oid = select(load(Path(".git")),path)
    if oid is None:
        raise ValueError("absent")
    dst,data = prepare(path,blob(Path(".git/objects"),oid))
    parts = dst.split(b"/")
    with ExitStack() as stack:
        fd = os.open(".",DIR)
        stack.callback(os.close,fd)
        for part in parts[:-1]:
            os.mkdir(part,0o700,dir_fd=fd)
            fd = os.open(part,DIR,dir_fd=fd)
            stack.callback(os.close,fd)
        file = os.open(parts[-1],os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=fd)
        stack.callback(os.close,file)
        while data:
            n = os.write(file,data)
            if not n:
                raise OSError("short write")
            data = data[n:]


if __name__ == "__main__":
    if sys.argv[1:-1] != ["checkout-index","--prefix=out/","--"]:
        sys.exit(2)
    try:
        export(os.fsencode(sys.argv[-1]))
    except (OSError,ValueError,zlib.error,subprocess.CalledProcessError):
        sys.exit(1)
