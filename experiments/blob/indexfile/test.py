"""Compare index envelopes with compiled Git in a temporary repository."""
import hashlib
import sys
import os
from pathlib import Path
import subprocess
import tempfile

git = "/git/git"
candidate = Path("candidate").resolve()
for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]


def run(*args, data=b"", status=0):
    p = subprocess.run(args, input=data, capture_output=True, timeout=30)
    assert p.returncode == status, (args,p.returncode,p.stderr[:150])
    if status:
        assert not p.stdout
    return p.stdout


driver = Path("verify.py").resolve()
index = Path(".git/index")


def header(n):
    return b"DIRC\0\0\0\2"+n.to_bytes(4,"big")


def seal(content):
    return content+hashlib.sha1(content).digest()


def ext(signature, payload):
    return signature+len(payload).to_bytes(4,"big")+payload


def check(raw, expected=None):
    index.write_bytes(raw)
    digest = hashlib.sha1(raw[:-20]).digest()
    if expected is None:
        run(candidate,data=digest+raw,status=2)
        run(sys.executable,driver,".git",status=2)
    else:
        assert run(candidate,data=digest+raw) == expected.to_bytes(4,"big")+raw[:-20]
        assert run(sys.executable,driver,".git") == b"%d\n"%expected


def compare(label):
    raw = index.read_bytes()
    n = run(git,"ls-files","-z").count(0)
    check(raw,n)
    print("  %-14s  %3d entries  %5d bytes" % (label,n,len(raw)))
    return raw


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    os.environ["GIT_INDEX_VERSION"] = "2"
    run(git,"init","-q","--object-format=sha1")
    run(git,"read-tree","--empty")
    compare("empty")
    blob = run(git,"hash-object","-w","--stdin",data=b"content").strip()
    rows = b"".join(b"100644 "+blob+b"\td/f%03d\n"%i for i in range(128))
    run(git,"update-index","--index-info",data=rows)
    compare("staged")
    run(git,"write-tree")
    cached = compare("cache tree")
    end = 12+128*72
    assert cached[end:end+4] == b"TREE"
    base = cached[:end]
    index.write_bytes(seal(base))
    compare("no extension")
    optional = ext(b"ZZZZ", b"test")
    index.write_bytes(seal(base+optional))
    compare("optional")
    print("PASS five counts match git ls-files and every content byte is preserved")
    index.write_bytes(seal(base+ext(b"zzzz", b"test")))
    run(git,"ls-files","-z",status=128)
    check(index.read_bytes())
    print("PASS Git and reader reject an unknown mandatory extension")
    for n in (1,16):
        check(seal(header(0)+ext(b"ABCD",b"")*n),0)
    check(seal(header(0)+optional*17))
    for length in (0,1,255,256,65535,65536):
        check(seal(header(0)+ext(b"XYZ1",bytes(length))),0)
    for delta in (0,1):
        check(seal(header(0)+ext(b"BIGX",bytes((1<<20)-40+delta))),0 if not delta else None)
    print("PASS 16 extensions and 1 MiB accepted, both limits enforced")
    for bad in (b"X", optional[:7], optional[:-1], optional+b"x", b"ZZZZ"+b"\xff"*4,
                ext(b"@AAA",b""),ext(b"[ABC",b""),header(1)[8:]):
        check(seal(header(0)+bad))
    check(seal(header(127)+base[12:]))
    check(seal(header(128)+base[12:-72]))
    print("PASS eight malformed suffixes and two count mismatches rejected after resealing")
    for pos in (12,len(cached)-21,len(cached)-20,len(cached)-1):
        changed = bytearray(cached)
        changed[pos] ^= 1
        check(bytes(changed))
    check(base+bytes(20))
    check(cached[:-1])
    check(b"")
    run(candidate,data=bytes(20)+cached,status=2)
    print("PASS changed content, wrong digests and truncated files rejected")
    index.rename(".git/saved")
    index.symlink_to("saved")
    run(sys.executable,driver,".git",status=2)
    index.unlink()
    os.mkfifo(index)
    run(sys.executable,driver,".git",status=2)
    print("PASS symlink and FIFO rejected")
