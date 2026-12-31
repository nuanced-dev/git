"""Write a bounded ordinary-file tree without requiring the referenced blobs."""
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from bigcached.cli import staged
from treewrite.write import write


def group(entries):
    root = {}
    for path,text in entries.items():
        parts = path.split(b"/")
        node = root
        for part in parts[:-1]:
            node = node.setdefault(part,{})
            if not isinstance(node,dict):
                raise ValueError("file-directory collision")
        if parts[-1] in node or any(not 1 <= len(name) <= 255 for name in parts):
            raise ValueError("unsupported path")
        node[parts[-1]] = bytes.fromhex(text.decode("ascii"))
    return root


def key(pair):
    return pair[0]+(b"/" if isinstance(pair[1],dict) else b"\0")


def level(objects,node):
    if len(node)>256:
        raise ValueError("directory limit")
    packet = bytearray()
    for name,value in sorted(node.items(),key=key):
        directory = isinstance(value,dict)
        oid = bytes.fromhex(level(objects,value).decode("ascii")) if directory else value
        packet.extend(bytes([directory,len(name)])+oid+name)
    body = subprocess.check_output([HERE/"candidate"],input=packet)
    return write(objects,body)


def tree():
    entries,raw = staged()
    result = level(Path(".git/objects"),group(entries))
    if staged()[1]!=raw:
        raise ValueError("index changed")
    return result


if __name__=="__main__":
    if sys.argv[1:]!=["write-tree","--missing-ok"]:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(tree()+b"\n")
    except (OSError,ValueError,zlib.error,subprocess.CalledProcessError):
        sys.exit(128)
