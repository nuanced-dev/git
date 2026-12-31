"""Create and check one staged source snapshot in a disposable repository."""
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from looseread.read import read, KINDS


def command(script,*args):
    return subprocess.run([sys.executable,HERE.parent/script,*args],
                          stdout=subprocess.PIPE,check=True).stdout.strip()


def snapshot(parent,message):
    tree = command("nestedtree/nested.py","write-tree")
    args = ["-p",parent] if parent else []
    oid = command("makecommit/create.py","commit-tree",tree,*args,"-m",message)
    kind,body = read(Path(".git/objects"),oid)
    packet = bytes([KINDS.index(kind),bool(parent)])+tree+parent+body
    subprocess.run([HERE/"candidate"],input=packet,check=True)
    return oid


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(2)
    sys.stdout.buffer.write(snapshot(sys.argv[1].encode("ascii"),sys.argv[2])+b"\n")
