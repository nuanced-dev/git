"""Write a bounded nested tree in a private standalone SHA-1 test repository."""
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from indexfile.verify import load
from indexsnapshot.snapshot import project
from looseread.read import read
from treewrite.write import write


def run(package, data):
    return subprocess.run([package/"candidate"], input=data, check=True,
                          stdout=subprocess.PIPE).stdout


def level(objects, rows):
    packet = b"".join(i+len(p).to_bytes(2,"big")+p for i,p in rows)
    groups = run(HERE.parent/"treegroup",packet)
    encoded = bytearray()
    while groups:
        kind,k,n = groups[:3]
        name = groups[3:3+n]
        groups = groups[3+n:]
        if not 0 < k <= len(rows) or not n or len(name) != n:
            raise ValueError("invalid group")
        if kind == 1:
            prefix = name+b"/"
            if any(not p.startswith(prefix) for _,p in rows[:k]):
                raise ValueError("wrong directory")
            child = level(objects,[(i,p[n+1:]) for i,p in rows[:k]])
            oid = bytes.fromhex(child.decode("ascii"))
        else:
            oid,path = rows[0]
            if kind or k != 1 or path != name:
                raise ValueError("wrong file")
        encoded.extend(bytes([kind,n])+oid+name)
        rows = rows[k:]
    if rows:
        raise ValueError("unconsumed rows")
    return write(objects,run(HERE,bytes(encoded)))


def nested(gitdir):
    packet = project(load(gitdir))
    objects = gitdir/"objects"
    rows = []
    while packet:
        n = int.from_bytes(packet[20:22],"big")
        if not n or len(packet) < 22+n:
            raise ValueError("bad snapshot")
        rows.append((packet[:20],packet[22:22+n]))
        packet = packet[22+n:]
    for oid in {i for i,_ in rows}:
        if read(objects,oid.hex().encode())[0] != b"blob":
            raise ValueError("expected a blob")
    return level(objects,rows)


if __name__ == "__main__":
    if sys.argv[1:] != ["write-tree"]:
        sys.exit(2)
    try:
        result = nested(Path(".git"))
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
    sys.stdout.buffer.write(result+b"\n")
