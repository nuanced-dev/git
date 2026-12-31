"""Read only the requested first-parent prefix."""
import re
import subprocess
import sys
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from headref.head import head
from looseread.read import read, kernel, load
from readtree.import_tree import populate
import hashlib


def recover(directory,selector):
    if not re.fullmatch(r"HEAD~(0|[1-9][0-9]?)",selector):
        raise ValueError("unsupported selector")
    n = int(selector[5:])
    if n > 31:
        raise ValueError("distance")
    tip = oid = head(directory)
    data = bytearray([n])+tip
    for depth in range(n+1):
        kind,body = read(directory/"objects",oid)
        if kind != b"commit":
            raise ValueError("expected commit")
        data.extend(oid+len(body).to_bytes(2,"big")+body)
        if depth == n:
            break
        step = subprocess.run([HERE.parent/"commitlink"/"candidate"],
                              input=b"\2\1"+body,stdout=subprocess.PIPE)
        step.check_returncode()
        if len(step.stdout) != 41 or step.stdout[0] != 2:
            raise ValueError("invalid edge")
        oid = step.stdout[1:]
    name = kernel(b"\0"+oid)
    raw = load(directory/"objects",name)
    digest = hashlib.sha1(raw).hexdigest().encode("ascii")
    data.extend(oid+name+digest+raw)
    tree = subprocess.run([HERE/"candidate"],input=data,stdout=subprocess.PIPE,check=True).stdout
    populate(directory,tree)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "read-tree":
        sys.exit(2)
    try:
        recover(Path(".git"),sys.argv[2])
    except (ValueError,OSError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
