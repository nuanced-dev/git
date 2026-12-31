"""Exercise actual Git objects and the existing writer protocol independently."""
import hashlib
import os
import subprocess as sp
from pathlib import Path
from tempfile import TemporaryDirectory

reader = Path("reader").resolve()
writer = Path("candidate").resolve()
git = os.environ.get("GIT_ORACLE", "/git/git")
os.environ.update(GIT_AUTHOR_NAME="Author Name", GIT_AUTHOR_EMAIL="author@email",
                  GIT_AUTHOR_DATE="1117148400 +0000", GIT_COMMITTER_NAME="Committer Name",
                  GIT_COMMITTER_EMAIL="committer@email", GIT_COMMITTER_DATE="1117150200 +0000")
a = b"Author Name <author@email> 1117148400 +0000"
c = b"Committer Name <committer@email> 1117150200 +0000"


def run(*args, data=b""):
    return sp.run(args, input=data, capture_output=True)


def call(*args, data=b""):
    proc = run(*args, data=data)
    assert proc.returncode == 0, (args, proc.stderr[:150])
    return proc.stdout


def check(body, parents, msg, author=a, committer=c):
    packed = (tree + bytes([len(parents)]) + b"".join(parents) +
              bytes([len(author)]) + author + bytes([len(committer)]) + committer + msg)
    assert call(reader, data=body) == packed
    assert call(writer, data=packed) == body
    return packed


def reject(body):
    result = run(reader, data=body)
    assert (result.returncode, result.stdout) == (2, b""), (body[:80], result)


def commit(parents, msg):
    args = [arg for parent in parents for arg in ("-p", parent)]
    oid = call(git, "commit-tree", tree, *args, data=msg).strip()
    body = call(git, "cat-file", "commit", oid)
    check(body, parents, msg)
    assert hashlib.sha1(b"commit %d\0" % len(body) + body).hexdigest().encode() == oid
    return oid


with TemporaryDirectory() as repo:
    os.chdir(repo)
    call(git, "init", "-q", "--object-format=sha1")
    tree = call(git, "write-tree").strip()
    root = commit([], b"comment text\n")  # t1100 fixture
    child = commit([root], b"")
    base = call(git, "cat-file", "commit", root).split(b"\n\n", 1)[0] + b"\n\n"
    for parents in ([], [root], [root, child], [child, root]):
        room = 9999 - len(base) - 48 * len(parents)
        for msg in (b"", b"\n", b"a\n\nb", b"parent bad\n", b"x" * (room-1), b"y" * room):
            commit(parents, msg)
        reject(base.replace(b"author ", b"".join(b"parent "+p+b"\n" for p in parents)
                            + b"author ") + b"x" * (room+1))
    print("PASS 26 Git commit-tree bodies and IDs including t1100, both merge orders and 9998/9999")
    print("PASS four over-limit bodies rejected")
    for n in (1, 254, 255):
        who = b"z"*n
        check(base.replace(a, who).replace(c, who), [], b"", who, who)
    binary = bytes(range(1, 256))
    check(base + binary, [], binary)
    pair = (b"parent " + root + b"\n") * 2
    check(base.replace(b"author ", pair + b"author "), [root, root], b"")
    print("PASS opaque identities, every nonzero message byte and repeated parent")
    for i in range(len(base)):
        reject(base[:i])
    malformed = [base.replace(tree, bad) for bad in (tree[:-1], tree+b"a", tree.upper(), b"g"*40)]
    malformed += [base.replace(who, bad) for who in (a,c)
                  for bad in (b"", b"x"*256, b"x\0y", b"x\ny")]
    malformed += [base.replace(b"author ", bad) for bad in
                  (b"author\t", b"Author ", b"parent 123\nauthor ", b"parent "+b"Z"*40+b"\nauthor ")]
    malformed += [base+b"\0", base.replace(b"tree ", b"xree "), base.replace(b"\n", b"\r\n")]
    for body in malformed:
        reject(body)
    print("PASS", len(base), "truncated headers and", len(malformed), "malformed/profile cases")
    nul = run(git, "hash-object", "-t", "commit", "--stdin", data=base+b"\0")
    assert nul.returncode == 128 and b"nulInCommit" in nul.stderr
    print("PASS Git independently rejects NUL message")
    for extra in (b"encoding ISO-8859-1\n", b"gpgsig example\n continuation\n"):
        body = base[:-1] + extra + b"\n"
        call(git, "hash-object", "-t", "commit", "--stdin", data=body)
        reject(body)
    third = commit([], b"third")
    octopus = call(git, "commit-tree", tree, "-p", root, "-p", child, "-p", third).strip()
    reject(call(git, "cat-file", "commit", octopus))
    print("PASS Git accepts encoding, signature header and three parents outside the profile")
