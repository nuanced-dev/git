"""Union of a supplied loose tree and the current index."""
from pathlib import Path
import os
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from treefiles.cli import files


def merge(tree, index):
    packet = len(tree).to_bytes(4, "big")+tree+index
    return subprocess.run([HERE/"candidate"], input=packet, check=True, stdout=subprocess.PIPE).stdout


def tracked(directory, oid):
    tree = files(directory,oid)
    index = subprocess.run([sys.executable,HERE.parent/"listfiles/cli.py","--git-dir",directory,
                            "ls-files","-z"],check=True,stdout=subprocess.PIPE).stdout
    return merge(tree,index)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(tracked(sys.argv[1],os.fsencode(sys.argv[2])))
    except (OSError,ValueError,subprocess.CalledProcessError,zlib.error):
        sys.exit(2)
