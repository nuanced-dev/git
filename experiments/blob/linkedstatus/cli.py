"""One regular path tracked at both HEAD and stage zero in a stable linked checkout."""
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


def status(path):
    if not 1<=len(path)<=4094 or any(p in (b"",b".",b"..",b".git") for p in path.split(b"/")):
        raise ValueError("invalid path")
    objects = Path.cwd().parent/"repo/.git/objects"
    line = root()
    request = line[:-1]+b":"+path
    rows = listing()
    matches = [r for r in rows.split(b"\0") if r[50:]==path]
    if len(matches)!=1:
        raise ValueError("missing or ambiguous stage row")
    row = matches[0]+b"\0"
    index = row[7:47]
    n = len(path).to_bytes(2,"big")
    subprocess.run([HERE/"candidate"],input=line+index+n+path+request+row,check=True)
    folder,head = resolve(objects,request)
    if folder:
        raise ValueError("expected a tracked file")
    a = blob(objects,index)
    present,b = working(path)
    data = bytes([present])+n+len(a).to_bytes(4,"big")
    result = subprocess.check_output([HERE.parent/"bigstatus/candidate"],input=data+head+index+path+a+b)
    if listing()!=rows or working(path)!=(present,b) or root()!=line:
        raise ValueError("changed observations")
    return result


if __name__=="__main__":
    flags = ["--literal-pathspecs","status","--porcelain=v1","-z","--untracked-files=no","--"]
    if sys.argv[1:-1]!=flags:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(status(os.fsencode(sys.argv[-1])))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
