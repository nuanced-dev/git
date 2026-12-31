"""Create an absent index in a private standalone Git directory."""
import re
import os
import stat
import struct
import hashlib
from pathlib import Path
import subprocess
import sys
import zlib

from looseread.read import load
from treedirs.dirs import fetch, packet, pair, projection


def pairs(files):
    return bytes([len(files)])+b"".join(pair(p,o) for p,o in files)


def prepare(root, oid):
    prefix, frame, _, rows = fetch(root, oid)
    dirs, records, files = [], [], []
    for directory, p, o in rows:
        if directory:
            dirs.append((p,o))
            header, data, _, children = fetch(root,o)
            records.append(bytes([len(p)])+len(data).to_bytes(2,"big")+header[40:]
                           +p+data+packet(children))
            files.extend((p+b"/"+n,v) for _,n,v in children)
        else:
            files.append((p,o))
        if len(files)>128:
            raise ValueError("too many files")
    start = prefix+projection(rows,dirs,b"")+bytes([len(records)])+b"".join(records)
    return start, files, frame


def staged(files):
    return bytes([len(files)])+b"".join(pair(p,bytes.fromhex(o.decode())) for p,o in files)


LIMIT = 1 << 20
LOCK = "index.lock"


def read_index(directory):
    try:
        fd = os.open("index", os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=directory)
    except FileNotFoundError:
        return None
    with os.fdopen(fd, "rb") as f:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("expected a regular index")
        data = f.read(LIMIT+1)
        if len(data) > LIMIT:
            raise ValueError("oversized index")
        return data


def owns(directory, identity):
    try:
        now = os.stat(LOCK, dir_fd=directory, follow_symlinks=False)
    except FileNotFoundError:
        return False
    return os.path.samestat(identity, now)


HERE = Path(__file__).resolve().parent


def fields(*values):
    return b"".join(len(v).to_bytes(2, "big")+v for v in values)


def read(root, files):
    for path, oid in files:
        name = oid[:2]+b"/"+oid[2:]
        raw = load(root, name)
        digest = hashlib.sha1(raw).hexdigest().encode()
        yield (path, raw[raw.index(0)+1:], name, digest, raw)


def encode(packet, checked, current):
    draft = subprocess.run([HERE.parent/"treeindexwrite"/"candidate"],
                           input=bytes(20)+packet,capture_output=True,check=True).stdout
    checksum = hashlib.sha1(draft[:-20]).digest()
    proposed = draft[:-20]+checksum
    computed = hashlib.sha1(proposed[:-20]).digest()
    observed = current or b""
    header = struct.pack(">BI",current is not None,len(observed))
    final = subprocess.run([HERE/"candidate"],input=header+computed+checksum+observed+checked,
                           capture_output=True,check=True).stdout
    if len(draft) < 32 or final != proposed:
        raise ValueError("inconsistent index")
    return final


def source(root, oid):
    if not re.fullmatch(b"[a-f0-9]{40}",oid):
        raise ValueError("expected full commit ID")
    path = oid[:2]+b"/"+oid[2:]
    frame = load(root,path)
    data = oid+path+hashlib.sha1(frame).hexdigest().encode()+frame
    # Tentative fetch only. The kernel derives the authoritative tree ID.
    start = frame.index(0)+6
    return len(data).to_bytes(2,"big")+data, frame[start:start+40]


def history(root, tip, depth):
    if not 0 <= depth < 32:
        raise ValueError("unsupported depth")
    oid = tip
    records = []
    for i in range(depth+1):
        header,_ = source(root,oid)
        frame = header[123:]
        body = frame[frame.index(0)+1:]
        records.append(fields(oid,body,header[42:83],header[83:123],frame))
        if i < depth:
            if body[46:53] != b"parent ":
                raise ValueError("missing parent")
            oid = body[53:93]
    return bytes([depth])+tip+bytes([len(records)])+b"".join(records), oid


def install(gitdir, tip, depth=0):
    chain, oid = history(Path(gitdir)/"objects", tip, depth)
    header, tree = source(Path(gitdir)/"objects",oid)
    start, files, frame = prepare(Path(gitdir)/"objects", tree)
    prefix = start+pairs(files)+staged(files)
    packet = prefix+frame
    witnesses = b"".join(fields(*row) for row in read(Path(gitdir)/"objects",files))
    checked = chain+header+prefix[40:]+witnesses+frame
    directory = os.open(gitdir, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fd = os.open(LOCK, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600, dir_fd=directory)
        identity = None
        try:
            with os.fdopen(fd, "wb", buffering=0) as lock:
                identity = os.fstat(fd)
                proposed = encode(packet, checked, read_index(directory))
                remaining = memoryview(proposed)
                while remaining:
                    n = os.write(fd, remaining)
                    if n <= 0:
                        raise OSError("short index write")
                    remaining = remaining[n:]
                os.fsync(fd)
            if not owns(directory, identity):
                raise OSError("index lock replaced")
            os.link(LOCK,"index",src_dir_fd=directory,dst_dir_fd=directory,follow_symlinks=False)
        finally:
            if identity is not None and owns(directory, identity):
                os.unlink(LOCK, dir_fd=directory)
        os.fsync(directory)
    finally:
        os.close(directory)


if __name__ == "__main__":
    if len(sys.argv) != 4 or not re.fullmatch(r"0|[1-9][0-9]?",sys.argv[3]):
        sys.exit(2)
    try:
        install(sys.argv[1], sys.argv[2].encode(),int(sys.argv[3]))
    except (OSError, ValueError, subprocess.CalledProcessError, zlib.error):
        sys.exit(2)
