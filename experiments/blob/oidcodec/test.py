"""Use Git tree storage and listing as independent binary and textual views."""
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


def compare(tree, entries):
    raw = run(git,"cat-file","tree",tree)
    listing = run(git,"ls-tree","-z",tree)
    for mode, name, expected in entries:
        prefix = mode+b" "+name+b"\0"
        assert raw.startswith(prefix)
        oid, raw = raw[len(prefix):len(prefix)+20], raw[len(prefix)+20:]
        row, listing = listing.split(b"\0",1)
        left, label = row.split(b"\t",1)
        printed_mode, kind, text = left.split()
        assert label == name and printed_mode == mode.zfill(6)
        assert kind == (b"tree" if mode == b"40000" else b"blob")
        assert run(candidate,data=b"\0"+oid) == text
        assert run(candidate,data=b"\1"+text) == oid
        assert expected in (oid,text)
        if name in (b"file",b"sub",b"x00"):
            print("  %-5s %s" % (name.decode(),text.decode()))
    assert not raw and not listing


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    run(git,"init","-q","--object-format=sha1")
    blob = run(git,"hash-object","-w","--stdin",data=b"payload").strip()
    sub = run(git,"mktree").strip()
    tree = run(git,"mktree","-z",data=b"100644 blob "+blob+b"\tfile\0"+
               b"040000 tree "+sub+b"\tsub\0"+b"100644 blob "+blob+b"\t\xff\t\n\0").strip()
    compare(tree,[(b"100644",b"file",blob),(b"40000",b"sub",sub),(b"100644",b"\xff\t\n",blob)])
    print("PASS three Git-created entries including a directory and a raw name")
    stream = bytes(range(256))+bytes(range(4))
    ids = [stream[i:i+20] for i in range(0,len(stream),20)]+[bytes(20),b"\xff"*20]
    entries = [(b"100644",b"x%02d"%i,raw) for i,raw in enumerate(ids)]
    body = b"".join(mode+b" "+name+b"\0"+oid for mode,name,oid in entries)
    tree = run(git,"hash-object","-w","-t","tree","--literally","--stdin",data=body).strip()
    compare(tree,entries)
    print("PASS 15 synthetic tree IDs cover every byte, all zeros and all ff")
    for i in range(40):
        raw = bytearray(blob)
        raw[i] = b"AFg/ :\0\xff"[i%8]
        run(candidate,data=b"\1"+raw,status=2)
    for op, n in ((0,20),(1,40)):
        for size in (0,n-1,n+1,2*n):
            run(candidate,data=bytes([op])+b"0"*size,status=2)
    for packet in (b"",b"\2"+bytes(20),b"\1"+blob+b"\n",b"\1"+blob.upper()):
        run(candidate,data=packet,status=2)
    assert run(git,"rev-parse","--verify",blob.upper()).strip() == blob
    print("PASS 40 invalid positions, eight lengths and four other rejections")
    print("PASS Git resolves uppercase while the canonical codec rejects it")
