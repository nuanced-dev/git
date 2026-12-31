"""Compare commit file reads in an isolated Git repository, including broken targets."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

git = "/git/git"
resolver = Path("show.py").resolve()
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


def show(commit, path, status=0):
    return run(sys.executable, resolver, root, commit, path, status=status)


def blob(data):
    return run(git, "hash-object", "-w", "--stdin", data=data).strip()


def tree(entries):
    return run(git, "mktree", "-z", data=b"".join(
        mode + b" " + oid + b"\t" + name + b"\0" for mode, oid, name in entries)).strip()


def check(parts):
    path = b"/".join(parts)
    expected = b"".join(bytes([len(p)]) + p for p in parts)
    assert run(candidate, data=path) == expected


for b in range(256):
    name = b"x"+bytes([b])+b"y"
    if b == 0:
        run(candidate, data=name, status=2)
    else:
        check(name.split(b"/"))
check([b"a"*255]*16)
bad = [b"",b".",b"..",b"/a",b"a/",b"a//b",b"a/./b",b"a/../b",b"a"*256,
       b"a/"*16+b"b",b"a/.",b"a/.."]
for p in bad:
    run(candidate, data=p, status=2)
print("PASS 256 byte probes, 4095-byte path and 12 syntax rejections")

with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    run(git, "init", "-q", "--object-format=sha1")
    root = Path(".git/objects")
    file, folder = b"100644 blob", b"040000 tree"
    cases = {b"empty":b"", b"bin":bytes(range(256)), b"src/main":b"no LF",
             b"src/lib/item":b"\0\xff\n", b"a.c":b"prefix", b"a/file":b"nested",
             b"x"*255:b"x"*9999, b"sp ace/\xff\t\n":b"raw", b"d/"*15+b"end":b"deep"}
    def build(items):
        files, dirs = [], {}
        for path, data in items.items():
            name, sep, rest = path.partition(b"/")
            if sep:
                dirs.setdefault(name,{})[rest] = data
            else:
                files.append((file, blob(data), name))
        return tree(files+[(folder,build(v),k) for k,v in dirs.items()])
    top = build(cases)
    tip = run(git, "commit-tree", top, data=b"read fixture\n").strip()
    for p, expected in cases.items():
        spec = tip+b":"+p
        actual = show(tip,p)
        # Without -- Git also stats the revision as a possible worktree name.
        if len(p) == 255:
            probe = subprocess.run([git, "show", spec], capture_output=True, timeout=30)
            assert probe.returncode == 128 and not probe.stdout and b"failed to stat" in probe.stderr
            print("Observed git show without -- rejects the long revision during stat")
        else:
            assert actual == run(git, "show", spec)
        assert actual == expected == run(git, "show", spec, "--") == run(git, "cat-file", "blob", spec)
        if p in (b"empty", b"bin", b"src/main", b"src/lib/item"):
            print("  %s:%-14s %3d bytes" % (tip[:10].decode(), p.decode(), len(actual)))
    print("PASS nine files match git show and cat-file blob through depth 16")
    for p in bad+[b"src",b"src/lib",b"bin/child",b"missing",b"SRC/main"]:
        show(tip,p,2)
    for src in (top,blob(b"bin"),tip.upper(),b"0"*40):
        show(src,b"bin",2)
    print("PASS 21 unsupported paths, endpoints and sources")
    excluded = tree([(b"100755 blob",blob(b"script"),b"script")])
    script = run(git,"commit-tree",excluded,data=b"mode").strip()
    assert run(git,"show",script+b":script") == b"script"
    show(script,b"script",2)
    oid = blob(cases[b"bin"])
    target = root / oid[:2].decode() / oid[2:].decode()
    target.unlink()
    show(tip,b"bin",2)
    target.write_bytes(b"malformed")
    show(tip,b"bin",2)
    print("PASS executable mode excluded, missing and corrupt loose blobs rejected")
