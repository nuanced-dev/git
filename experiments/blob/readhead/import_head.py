"""Populate a missing index from a stable loose HEAD commit."""
import hashlib
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from headref.head import head
from looseread.read import kernel, load
from readtree.import_tree import populate


def recover(directory):
    oid = head(directory)
    name = kernel(b"\0"+oid)
    raw = load(directory/"objects",name)
    digest = hashlib.sha1(raw).hexdigest().encode("ascii")
    tree = subprocess.run([HERE/"candidate"],input=oid+name+digest+raw,
                          stdout=subprocess.PIPE,check=True).stdout
    populate(directory,tree)


if __name__ == "__main__":
    if sys.argv[1:] != ["read-tree","HEAD"]:
        sys.exit(2)
    try:
        recover(Path(".git"))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
