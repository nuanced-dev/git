"""Resolve a linked worktree's root in the private sibling layout."""
import hashlib
from pathlib import Path
import subprocess
import sys
import zlib

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from linkedhead.cli import resolve
from looseread.read import kernel, load, read


def root():
    head = resolve()
    objects = Path.cwd().parent/"repo/.git/objects"
    name = kernel(b"\0"+head[:-1])
    raw = load(objects,name)
    digest = hashlib.sha1(raw).hexdigest().encode("ascii")
    line = subprocess.check_output([here/"candidate"],input=head+name+digest+raw)
    kind,_ = read(objects,line[:-1])
    if kind!=b"tree":
        raise ValueError("expected root tree")
    return line


if __name__=="__main__":
    if sys.argv[1:]!=["rev-parse","--verify","HEAD^{tree}"]:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(root())
    except (ValueError,OSError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
