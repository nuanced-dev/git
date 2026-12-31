"""Compare complete tree listings in an isolated Git repository, including broken targets."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

git = "/git/git"
resolver = Path("cli.py").resolve()
candidate = resolver.with_name("candidate")
for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]
os.environ.update(GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="test@example.org",
                  GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="test@example.org",
                  GIT_AUTHOR_DATE="1117148400 +0000", GIT_COMMITTER_DATE="1117148400 +0000")


def run(*args, data=b"", status=0):
    p = subprocess.run(args, input=data, capture_output=True, timeout=30)
    assert p.returncode == status, (args, p.returncode, p.stderr[:160])
    if status:
        assert not p.stdout
    return p.stdout


def args(oid):
    return ("--git-dir", ".git", "ls-tree", "-z", oid)


def listing(oid, status=0):
    return run(sys.executable,resolver,*args(oid),status=status)


def write_tree(raw):
    return run(git,"hash-object","-w","-t","tree","--literally","--stdin",data=raw).strip()


def compare(oid):
    body = run(git,"cat-file","tree",oid)
    result = run(git,*args(oid))
    assert result == listing(oid) == run(candidate,data=body)
    return result


def entry(name, oid, directory=False):
    return (b"40000 " if directory else b"100644 ")+name+b"\0"+bytes.fromhex(oid.decode())


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    run(git,"init","-q","--object-format=sha1")
    empty = run(git,"mktree").strip()
    assert compare(empty) == b""
    blob = run(git,"hash-object","-w","--stdin",data=b"file").strip()
    sub = run(git,"mktree",data=b"100644 blob "+blob+b"\tinside\n").strip()
    assert compare(sub).endswith(b"\tinside\0")
    names = [b"a.c",b"a",b"a0",b"b\t\n",b"c"*255,b"\xff"]
    records = [(b"040000 tree "+sub if n == b"a" else b"100644 blob "+blob)+b"\t"+n+b"\0"
               for n in names]
    top = run(git,"mktree","-z",data=b"".join(reversed(records))).strip()
    assert compare(top) == b"".join(records)
    for row in records[:3]:
        print("  "+repr(row))
    print("PASS empty, nested and mixed trees match Git including raw names")
    dangling = write_tree(entry(b"absent",b"01"*20))
    assert compare(dangling) == b"100644 blob "+b"01"*20+b"\tabsent\0"
    print("PASS missing child listed without dereferencing it")
    big = [("%02x"%i).encode() for i in range(256)]
    big += [b"z"+bytes([i]) for i in range(65,153)]
    big[-1] += b"x"*23
    raw = b"".join(entry(n,empty,True) for n in big)
    assert len(raw) == 9999
    rows = compare(write_tree(raw))
    assert rows.count(b"\0") == 344 and len(rows) == 344*56+23
    print("PASS 9999 input bytes produce 344 rows and %d output bytes" % len(rows))
    first = entry(b"a",blob)
    for bad in [raw+b"x",first[:-1],first+b"!",first+first,first+entry(b"A",blob),
                first+entry(b"a.c",blob)+entry(b"a",empty,True),
                entry(b"x/y",blob),entry(b"",blob),entry(b"x"*256,blob),
                first.replace(b"100644",b"100755")]:
        run(candidate,data=bad,status=2)
        listing(write_tree(bad),2)
    print("PASS ten malformed or excluded bodies rejected without partial output")
    for bad in (blob,top.upper(),b"0"*40,top[:7]):
        listing(bad,2)
    assert run(git,*args(top.upper())) == b"".join(records)
    run(sys.executable,resolver,"--git-dir",".git","ls-tree",top,status=2)
    print("PASS four invalid or excluded sources and omitted -z rejected")
