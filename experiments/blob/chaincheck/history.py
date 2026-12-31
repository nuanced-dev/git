"""Read only the requested first-parent prefix."""
import hashlib
import re
import subprocess
import sys
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from headref.head import head
from looseread.read import kernel, load


def history(directory,selector):
    if not re.fullmatch(r"HEAD~(0|[1-9][0-9]?)",selector):
        raise ValueError("unsupported selector")
    n = int(selector[5:])
    if n > 31:
        raise ValueError("distance")
    tip = oid = head(directory)
    data = bytearray([n])+tip
    for depth in range(n+1):
        name = kernel(b"\0"+oid)
        raw = load(directory/"objects",name)
        digest = hashlib.sha1(raw).hexdigest().encode("ascii")
        result = kernel(b"\1"+oid+name+digest+raw)
        body = result[1:]
        if result[:1] != b"\2":
            raise ValueError("expected commit")
        data.extend(oid+len(body).to_bytes(2,"big")+body)
        data.extend(name+digest+len(raw).to_bytes(2,"big")+raw)
        if depth == n:
            break
        step = subprocess.run([HERE.parent/"commitlink"/"candidate"],
                              input=b"\2\1"+body,stdout=subprocess.PIPE)
        step.check_returncode()
        if len(step.stdout) != 41 or step.stdout[0] != 2:
            raise ValueError("invalid edge")
        oid = step.stdout[1:]
    return subprocess.run([HERE/"candidate"],input=data,stdout=subprocess.PIPE,check=True).stdout


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1:3] != ["rev-parse","--verify"]:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(history(Path(".git"),sys.argv[3]))
    except (ValueError,OSError,subprocess.CalledProcessError,zlib.error):
        sys.exit(128)
