"""Validate the complete first-parent walk before printing any lines."""
import subprocess
import sys
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from headref.head import head
from looseread.read import read


def history(directory):
    tip = oid = head(directory)
    data = bytearray(tip)
    for _ in range(32):
        kind,body = read(directory/"objects",oid)
        if kind != b"commit":
            raise ValueError("expected commit")
        data.extend(oid+len(body).to_bytes(2,"big")+body)
        step = subprocess.run([HERE.parent/"commitlink"/"candidate"],
                              input=b"\2\1"+body,stdout=subprocess.PIPE)
        if step.returncode == 2:
            # M15 may also reject malformed commits. The final kernel
            # independently checks every body and requires a real root.
            break
        step.check_returncode()
        if len(step.stdout) != 41 or step.stdout[0] != 2:
            raise ValueError("invalid edge")
        oid = step.stdout[1:]
    return subprocess.run([HERE/"candidate"],input=data,stdout=subprocess.PIPE,check=True).stdout


if __name__ == "__main__":
    if sys.argv[1:] != ["rev-list","--first-parent","HEAD"]:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(history(Path(".git")))
    except (ValueError,OSError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
