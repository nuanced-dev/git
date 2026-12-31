"""Write a linked stage-zero snapshot to the checked shared object directory."""
import os
from pathlib import Path
import stat
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from linkedadd.cli import destinations, staged
from linkedstage.cli import regular
from presenttree.cli import observe
from bigtree.cli import group, level


def store():
    admin = destinations()
    root = Path.cwd()
    marker = root/".git"
    base = root.parent/"repo/.git"
    objects = base/"objects"
    fields = (regular(marker),regular(admin/"gitdir"),os.fsencode(admin),os.fsencode(marker),
              regular(admin/"commondir",6),os.fsencode(base),os.fsencode(base/"worktrees")+b"/",
              os.fsencode(root.name))
    packet = b"".join(len(x).to_bytes(2,"big")+x for x in fields)
    subprocess.run([HERE/"candidate"],input=packet+os.fsencode(objects),check=True)
    if not stat.S_ISDIR(objects.lstat().st_mode):
        raise ValueError("object directory")
    return objects


def tree():
    objects = store()
    entries,raw = staged()
    ids = list(entries.values())
    for start in range(0,len(ids),128):
        packet = b"".join(x+observe(objects,x) for x in ids[start:start+128])
        subprocess.run([HERE.parent/"presenttree/candidate"],input=packet,check=True)
    result = level(objects,group(entries))
    if store()!=objects or staged()[1]!=raw:
        raise ValueError("worktree or index changed")
    return result


if __name__=="__main__":
    if sys.argv[1:]!=["write-tree"]:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(tree()+b"\n")
    except (OSError,ValueError,zlib.error,subprocess.CalledProcessError):
        sys.exit(128)
