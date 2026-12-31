"""Audit write-tree for a pair of staged edits with later working drafts."""
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from linkedpairtree.cli import PATHS, write as paired_tree
from linkedadd.cli import staged
from linkedwrite.cli import store
from linkedstatus.cli import working
from treepath.cli import resolve
from largeblob.cli import blob


def packet(fields):
    return b"".join(len(v).to_bytes(4,"big")+v for v in fields)


def write():
    objects = store()
    entries,raw = staged()
    rows = dict(zip(entries,raw,strict=True))
    drafts = [working(path) for path in PATHS]
    if any(path not in rows for path in PATHS) or not all(present for present,_ in drafts):
        raise ValueError("expected two staged paths with working files")
    bodies = [blob(objects,entries[path]) for path in PATHS]
    line = paired_tree()
    fields,contents = [line],[]
    for path,body,(_,draft) in zip(PATHS,bodies,drafts):
        request = line[:-1]+b":"+path
        folder,oid = resolve(objects,request)
        if folder:
            raise ValueError("expected a blob")
        fields.extend((path,request,oid,rows[path]))
        contents.extend((body,blob(objects,oid),draft))
    subprocess.run([HERE/"candidate"],input=packet(fields+contents),check=True)
    if store()!=objects or staged()[1]!=raw or drafts!=[working(path) for path in PATHS]:
        raise ValueError("checkout changed")
    return line


if __name__=="__main__":
    if sys.argv[1:]!=["write-tree"]:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(write())
    except (OSError,ValueError,zlib.error,subprocess.CalledProcessError):
        sys.exit(128)
