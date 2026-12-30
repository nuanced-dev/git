"""Compare the verdict-matched tree reader and writer with Git in a new repository."""
import hashlib
import itertools
import random
import subprocess
import tempfile

if not __debug__:
    raise RuntimeError("Run with assertions enabled")

git = "/git/git"
raw_id = bytes(range(20))
accepted = rejected = 0


def invoke(exe, data, status=0):
    p = subprocess.run(["./" + exe], input=data, capture_output=True)
    assert p.returncode == status, (exe, data[:90], len(data), p.returncode, p.stderr)
    return p.stdout


def reject(body):
    global rejected
    assert invoke("reader", body, 2) == b""
    rejected += 1


def record(name, directory=False, oid=raw_id):
    return (b"40000 " if directory else b"100644 ") + name + b"\0" + oid


def check(repo, entries):
    """Ask Git to sort, store, return and list a tree, with raw names throughout."""
    global accepted
    assert len(set(n for n, _, _ in entries)) == len(entries)

    def ls_line(n, d, oid):
        return (b"040000 tree " if d else b"100644 blob ") + oid.hex().encode() + b"\t" + n + b"\0"

    listing = b"".join(ls_line(*e) for e in entries)
    tree = repo("mktree", "--missing", "-z", data=listing).strip()
    body = repo("cat-file", "tree", tree)
    ordered = sorted(entries, key=lambda e: e[0] + (b"/" if e[1] else b"\0"))
    assert repo("ls-tree", "-z", tree) == b"".join(ls_line(*e) for e in ordered)
    assert body == b"".join(record(*e) for e in ordered)
    assert tree == hashlib.sha1(b"tree %d\0" % len(body) + body).hexdigest().encode()
    wire = b"".join(bytes([d, len(n)]) + n + oid for n, d, oid in ordered)
    decoded = invoke("reader", body)
    assert decoded == wire, (decoded[:90], wire[:90])
    assert invoke("candidate", decoded) == body
    accepted += 1
    return body


def suite(repo):
    check(repo, [])
    print("PASS empty Git body decodes to zero entries and re-encodes to zero bytes", flush=True)
    check(repo, [(b"a0", False, raw_id), (b"a", True, bytes(20)), (b"a.c", False, b"\xff"*20)])
    check(repo, [(b"\xff\n\t ", False, b"\0/ \xff"*5), (b"x"*255, True, raw_id)])
    print("PASS Git mktree / cat-file / ls-tree, empty, a.c < a/ < a0, binary names and IDs", flush=True)

    # Each mode at exactly 9999 bytes, then one byte beyond.
    for d in (False, True):
        prefix = [(bytes([65+i])*255, d, raw_id) for i in range(35)]
        last = 9999 - sum(len(record(*e)) for e in prefix) - len(record(b"", d))
        body = check(repo, prefix + [(b"z"*last, d, raw_id)])
        assert len(body) == 9999
        reject(body[:-21] + b"z" + body[-21:])

    middle = [(b"a." + b"%03d" % i, bool(i % 2), raw_id) for i in range(300)]
    check(repo, [(b"a", False, raw_id)] + middle + [(b"a0", True, raw_id)])
    distant = b"".join(record(*e) for e in middle)
    reject(record(b"a") + distant + record(b"a", True))
    reject(distant + record(b"a.298x"))
    print("PASS both modes at 9999/10000 bytes, 302 entries, distant duplicate, late inversion", flush=True)

    # Exhaust the one-byte alphabet and fill the rest with two-byte names.
    dense = [(bytes([i]), True, raw_id) for i in range(1, 256) if i != 47]
    dense += [(bytes([1, i]), True, raw_id) for i in range(1, 101) if i != 47]
    assert len(dense) == 353 and len(check(repo, dense)) == 9983
    print("PASS 353 directories including every permitted one-byte name", flush=True)

    # Truncation exactly at a record boundary is a valid shorter tree.
    first = record(b"a")
    second = record(b"b", True, bytes(reversed(raw_id)))
    for i in range(1, len(first + second)):
        if i == len(first):
            assert invoke("reader", first) == b"\0\1a" + raw_id
        else:
            reject((first + second)[:i])
    for d, e in itertools.product((False, True), repeat=2):
        reject(record(b"a", d) + record(b"a", e, bytes(20)))
        reject(record(b"b", d) + record(b"a", e))
    reject(first + record(b"a.c") + record(b"a", True))
    reject(record(b"a", True) + record(b"a.c"))
    for name in (b"", b"a/b", b"n"*256, b"n"*9900):
        reject(record(name))
    for bad in (b"100644 a", b"100644 a/" + raw_id, first + b"\0", first + b"\xff"*20,
                b"tree 0\0", b"\0"*9999, b"40000 x\0" + bytes(19)):
        reject(bad)
    for mode in (b"040000 ", b"0100644 ", b"10064 ", b"100640 ", b"100644\t", b"40001 ", b"40000\t"):
        reject(mode + b"a\0" + raw_id)
    print("PASS truncated records, malformed names and modes, extra bytes, duplicates and inversions", flush=True)

    # These are real Git encodings outside our deliberately narrower profile.
    for mode, kind in [(b"100755", b"blob"), (b"120000", b"blob"), (b"160000", b"commit")]:
        line = mode + b" " + kind + b" " + raw_id.hex().encode() + b"\tx\0"
        tree = repo("mktree", "-z", "--missing", data=line).strip()
        assert repo("ls-tree", "-z", tree) == line
        reject(repo("cat-file", "tree", tree))
    print("PASS Git accepts executable, symlink and gitlink modes excluded by the profile", flush=True)

    rng = random.Random(0xDEC0DE)
    for _ in range(48):
        entries = []
        for i in range(rng.randrange(1, 25)):
            name = bytes([65+i]) + rng.randbytes(rng.randrange(255)).replace(b"/", b"_").replace(b"\0", b"!")
            entries.append((name, bool(rng.randrange(2)), rng.randbytes(20)))
        rng.shuffle(entries)
        check(repo, entries)
    print(f"PASS {accepted} Git tree round trips, {rejected} rejections with empty stdout, 1 valid prefix", flush=True)


with tempfile.TemporaryDirectory() as cwd:
    def repo(*args, data=b""):
        return subprocess.check_output([git, *args], cwd=cwd, input=data)

    repo("init", "--quiet", "--object-format=sha1", "--template=")
    suite(repo)
