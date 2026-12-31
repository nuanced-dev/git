"""Propose a diff for HEAD~N and HEAD. Only the checker emits rows."""
import hashlib
import re
from looseread.read import load
from pathlib import Path
import subprocess
import sys
import zlib

from twolevel.files import prepare, pairs

KERNEL = Path(__file__).resolve().with_name("candidate")


def packet(snapshot):
    prefix, files, frame = snapshot
    data = prefix[40:]+pairs(files)+frame
    return len(data).to_bytes(4,"big")+data


def proposal(old, new):
    a,b = dict(old),dict(new)
    rows = []
    for p in sorted(a.keys()|b.keys()):
        x,y = a.get(p,b""),b.get(p,b"")
        code = 0 if x==y else 65 if not x else 68 if not y else 77
        rows.append(bytes([len(x),len(y),code])+len(p).to_bytes(2,"big")+x+y+p)
    return b"".join(rows)


def source(root, oid):
    if not re.fullmatch(b"[a-f0-9]{40}",oid):
        raise ValueError("expected full commit ID")
    path = oid[:2]+b"/"+oid[2:]
    frame = load(root,path)
    data = oid+path+hashlib.sha1(frame).hexdigest().encode()+frame
    # Tentative fetch only. The kernel derives the authoritative tree ID.
    start = frame.index(0)+6
    return len(data).to_bytes(2,"big")+data, frame[start:start+40]


from headref.head import head
from looseread.read import kernel
HERE = KERNEL.parent


def prefix(directory,selector):
    if not re.fullmatch(r"HEAD~(0|[1-9][0-9]?)",selector):
        raise ValueError("unsupported selector")
    n = int(selector[5:])
    if n > 31:
        raise ValueError("distance")
    tip = oid = head(directory)
    data = bytearray([n])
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
    return data,oid,tip


def diff(directory,selector):
    chain,before,after = prefix(directory,selector)
    root = directory/"objects"
    left,x = source(root,before)
    right,y = source(root,after)
    a = prepare(root,x)
    b = prepare(root,y)
    data = chain+left+right+packet(a)+packet(b)+proposal(a[1],b[1])
    return subprocess.run([KERNEL],input=data,stdout=subprocess.PIPE,check=True).stdout


if __name__ == "__main__":
    if len(sys.argv)!=2:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(diff(Path(".git"),sys.argv[1]))
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
