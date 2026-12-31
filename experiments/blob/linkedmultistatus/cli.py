"""One to 128 regular paths tracked at both HEAD and stage zero in a stable linked checkout."""
import os
from pathlib import Path
import stat
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from linkedtree.cli import root
from linkedstage.cli import listing, regular
from treepath.cli import resolve
from largeblob.cli import blob


def working(path):
    file = Path(os.fsdecode(path))
    try:
        for parent in reversed(file.parents[:-1]):
            if not stat.S_ISDIR(parent.lstat().st_mode) or os.path.lexists(parent/".git"):
                raise ValueError("unexpected directory")
        mode = file.lstat().st_mode
        if not stat.S_ISREG(mode) or mode & 0o111:
            raise ValueError("expected a non-executable regular file")
        return True,regular(file,99999)
    except FileNotFoundError:
        return False,b""


def observe(path,line,rows):
    if not 1<=len(path)<=4094 or any(p in (b"",b".",b"..",b".git") for p in path.split(b"/")):
        raise ValueError("invalid path")
    objects = Path.cwd().parent/"repo/.git/objects"
    request = line[:-1]+b":"+path
    row, = [r+b"\0" for r in rows.split(b"\0") if r[50:]==path]
    index = row[7:47]
    folder,head = resolve(objects,request)
    if folder:
        raise ValueError("expected a tracked file")
    present,data = working(path)
    return [path,request,index,row,head,blob(objects,index),bytes([present]),data]


def packet(fields):
    return ((len(fields)-1)//8).to_bytes(2,"big")+b"".join(len(v).to_bytes(4,"big")+v for v in fields)


def status(paths):
    names = sorted(paths)
    if not 1<=len(names)<=128:
        raise ValueError("expected 1 to 128 paths")
    line,rows = root(),listing()
    records = [observe(name,line,rows) for name in names]
    result = subprocess.check_output([HERE/"candidate"],input=packet([line]+[v for f in records for v in f]))
    for f in records:
        if working(f[0])!=(bool(f[6][0]),f[7]):
            raise ValueError("changed working file")
    if listing()!=rows or root()!=line:
        raise ValueError("changed checkout")
    return result


if __name__=="__main__":
    flags = ["--literal-pathspecs","status","--porcelain=v1","-z","--untracked-files=no","--"]
    if sys.argv[1:1+len(flags)]!=flags:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(status(map(os.fsencode,sys.argv[1+len(flags):])))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
