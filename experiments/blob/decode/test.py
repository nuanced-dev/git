import hashlib
import random
import subprocess

def check(frame, payload=None):
    p = subprocess.run(["./candidate"], input=frame, capture_output=True)
    if payload is None:
        assert (p.returncode, p.stdout) == (2, b""), (frame[:20], p)
    else:
        assert (p.returncode, p.stdout) == (0, payload), (frame[:20], p)
        assert b"blob %d\0" % len(p.stdout) + p.stdout == frame
        git = subprocess.check_output(["/git/git", "hash-object", "--stdin"], input=payload)
        assert git == hashlib.sha1(frame).hexdigest().encode() + b"\n"

rng = random.Random(42)
valid = invalid = 0
for n in [0,1,8,9,10,11,98,99,100,101,998,999,1000,1001,9998,9999] + [rng.randrange(10000) for _ in range(64)]:
    b = rng.randbytes(n)
    x = b"blob %d\0" % n + b
    check(x, b)
    valid += 1
    for bad in [x[:-1], x+b"\0", b"blob 0"+x[5:], b"tree"+x[4:], b"blob %d " % n + b]:
        check(bad)
        invalid += 1
for bad in [b"", b"blob \0", b"blob +1\0a", b"blob 10000\0"+bytes(10000), b"blob 1\0ab"]:
    check(bad)
    invalid += 1
check(b"blob 3\0\0\xff\0", b"\0\xff\0")
print(f"PASS {valid+1} canonical round trips and Git IDs, {invalid} malformed frames rejected")
