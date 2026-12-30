import hashlib
import itertools
from pathlib import Path
import subprocess

def call(*args, **kwargs):
    return subprocess.run(args, capture_output=True, **kwargs)

if not __debug__:
    raise RuntimeError('Run with assertions enabled')

order = Path.cwd() / 'order'
# Link only the needed sections of unmodified upstream tree.c.
shim = b"""
#include "git-compat-util.h"
#include "tree.h"
int main(int n, char **a) {
    return base_name_compare(a[1], strlen(a[1]), atoi(a[2]),
                             a[3], strlen(a[3]), atoi(a[4])) < 0 ? 0 : 1;
}
"""
subprocess.run(["cc", "-I.", "-ffunction-sections", "-fdata-sections", "-Wl,--gc-sections",
                "-x", "c", "-", "tree.c", "-o", order], input=shim, cwd="/git", check=True)

def check(entries, valid=True):
    data = body = b""
    for i, (name, directory) in enumerate(entries):
        oid = hashlib.sha1(bytes([i%256])+name).digest()
        data += bytes([directory,len(name)]) + name + oid
        body += (b"40000 " if directory else b"100644 ") + name + b"\0" + oid
    p = call("./candidate", input=data)
    if not valid:
        assert (p.returncode,p.stdout) == (2,b""), (entries,p)
        return
    assert (p.returncode,p.stdout) == (0,body), (entries,p)
    oid = subprocess.check_output(["/git/git","hash-object","-t","tree","--stdin"], input=p.stdout)
    assert oid == hashlib.sha1(b"tree %d\0"%len(body)+body).hexdigest().encode()+b"\n"

check([])
check([(b"a.c",0),(b"a",1),(b"a0",0)])
check([(b"a",0),(b"a.c",0),(b"a",1)], False)
for name in [b"",b"a/b",b"a\0b"]:
    check([(name,0)], False)
check([(b"x"*255,1)])
check([(str(i).zfill(4).encode(),0) for i in range(320)], False)
print("PASS 8 edge cases including file a / file a.c / directory a rejection", flush=True)
before = {}
variants = list(itertools.product([b"a",b"a.c",b"a0",b"a\x01",b"ab",b"\xff"],[0,1]))
for a,b in itertools.permutations(variants, 2):
    result = call(order,a[0],str(0o40000 if a[1] else 0o100644),
                  b[0],str(0o40000 if b[1] else 0o100644))
    assert result.returncode in [0,1]
    before[a,b] = result.returncode == 0 and a[0] != b[0]
    check([a,b], before[a,b])
    pairs = len(before)
    if pairs % 44 == 0:
        print(f"Compared {pairs}/132 pairs", flush=True)
print(f"PASS {pairs} ordered pairs vs upstream base_name_compare with unique names, exact bodies and Git tree IDs, 8 edge cases")

# Reuse the compiled comparator results for every pair of positions.
accepted = 0
for triple in itertools.product(variants, repeat=3):
    valid = all(before.get(pair, False) for pair in itertools.combinations(triple, 2))
    check(triple, valid)
    accepted += valid
assert accepted == 160  # choose three distinct names, then assign modes
print(f"PASS 1728 triples including repeats, {accepted} accepted in Git order", flush=True)

# Both modes at the exact limit, with all pairs checked by the driver.
for directory in (0, 1):
    overhead = 28 - directory
    prefix = [(bytes([65+i])*255, directory) for i in range(35)]
    last = 9999 - 35*(255+overhead) - overhead
    check(prefix + [(b"z"*last, directory)])
    check(prefix + [(b"z"*(last+1), directory)], False)

# Long suffix, including a late inversion and an ordered duplicate across modes.
middle = [(b"a."+str(i).zfill(3).encode(), i % 2) for i in range(300)]
check([(b"a",0)] + middle + [(b"a0",1)])
check([(b"a",0)] + middle + [(b"a",1)], False)
check(middle + [(b"a.298x",0)], False)
for d in (0, 1):
    check([(b"x",d)]*2, False)

record = b"\x01\x01a" + bytes(range(20))
for broken in [bytes([2])+record[1:], record+b"\0",
               *[record[:i] for i in range(1,len(record))]]:
    p = call("./candidate", input=broken)
    assert (p.returncode, p.stdout) == (2, b""), (broken, p)
print("PASS 9999/10000 in both modes, 302-entry order and distant duplicate, late inversion, identical pairs, 24 malformed inputs")
