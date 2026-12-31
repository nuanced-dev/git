"""Update one regular file in a private standalone SHA-1 Git directory."""
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from indexsnapshot.snapshot import project
from indexinstall.install import install


def snapshot(expected):
    if expected is None:
        return b""
    packets = project(expected)
    offset = 12
    cursor = 0
    while cursor < len(packets):
        width = int.from_bytes(packets[cursor+20:cursor+22],"big")
        cursor += 22+width
        offset += ((62+width)//8+1)*8
    if cursor != len(packets) or offset > len(expected)-20:
        raise ValueError("inconsistent packet lengths")
    ext = expected[offset:-20]
    if ext and (len(ext) < 8 or ext[:4] != b"TREE" or
                int.from_bytes(ext[4:8],"big") != len(ext)-8):
        raise ValueError("cannot preserve extension")
    return packets


def update(gitdir, expected, oid, path):
    if len(oid) != 20 or not any(oid) or len(path) > 4094:
        raise ValueError("unsupported ID or path")
    request = oid+len(path).to_bytes(2,"big")+path+snapshot(expected)
    result = subprocess.run([HERE/"candidate"],input=request,capture_output=True,check=True)
    return install(gitdir,expected,result.stdout)
