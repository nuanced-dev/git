"""Compare ls-files -z with compiled Git in a temporary repository."""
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


driver = Path("cli.py").resolve()
index = Path(".git/index")
args = ("--git-dir", ".git", "ls-files", "-z")


def compare(label, paths):
    expected = b"".join(p+b"\0" for p in sorted(paths))
    assert run(git, *args) == expected == run(sys.executable, driver, *args)
    print(f"{label:16} {len(paths):3} paths  {len(expected):5} bytes")


def reject():
    run(sys.executable, driver, *args, status=2)


def reseal(content):
    index.write_bytes(content+hashlib.sha1(content).digest())
    reject()


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    run(git, "init", "-q", "--object-format=sha1")
    assert not run(git, *args)
    reject()
    run(git, "read-tree", "--empty")
    compare("empty", [])
    paths = [b"d/z", b"d.a", b"d0", b"-z", b"a\nb", b"a\tb", b"\xff", b"file"]
    for path in paths:
        os.makedirs(os.path.dirname(path) or b".", exist_ok=True)
        with open(path, "wb") as f:
            f.write(path)
    run(git, "add", "--", ".")
    compare("raw names", paths)
    os.unlink("file")
    Path("untracked").write_bytes(b"?")
    Path("d/z").write_bytes(b"changed")
    compare("worktree drift", paths)
    run(git, "write-tree")
    assert b"TREE" in index.read_bytes()
    compare("cache tree", paths)
    oid = run(git, "hash-object", "-w", "--stdin", data=b"x").strip()

    def stage(names):
        run(git, "update-index", "-z", "--index-info",
            data=b"".join(b"100644 "+oid+b"\t"+n+b"\0" for n in names))

    run(git, "read-tree", "--empty")
    many = [b"%03d" % i for i in range(128)]
    stage(many)
    compare("limit", many)
    good = index.read_bytes()
    stage([b"128"])
    assert run(git, *args).count(b"\0") == 129
    reject()
    print("PASS 5 Git listings, absent index and 129 entries excluded")
    index.write_bytes(good[:-1]+bytes([good[-1]^1]))
    reject()
    body = good[:-20]
    last = 12+127*72
    for offset, value in [(11,b"\x7f"), (last+60,b"\x10"), (last+62,b"126"),
                          (last+62,b"001"), (last+65,b"x"), (last+27,b"\xed")]:
        reseal(body[:offset]+value+body[offset+len(value):])
    reseal(body[:last+64])
    print("PASS checksum and 7 resealed failures, no partial stdout")
    index.unlink()
    index.symlink_to("../untracked")
    reject()
    run(sys.executable, driver, *args[:-1], status=2)
    print("PASS symlink and unsupported command refused")
