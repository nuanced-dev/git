import hashlib
import itertools
import subprocess

def call(*args, **kwargs):
    return subprocess.run(args, capture_output=True, **kwargs)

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
                "-x", "c", "-", "tree.c", "-o", "/tmp/order"], input=shim, cwd="/git", check=True)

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
pairs = 0
for a,b in itertools.permutations(itertools.product([b"a",b"a.c",b"a0",b"a\x01",b"ab",b"\xff"],[0,1]),2):
    result = call("/tmp/order",a[0],str(0o40000 if a[1] else 0o100644),
                  b[0],str(0o40000 if b[1] else 0o100644))
    assert result.returncode in [0,1]
    check([a,b], result.returncode == 0 and a[0] != b[0])
    pairs += 1
print(f"PASS {pairs} ordered pairs vs upstream base_name_compare with unique names, exact bodies and Git tree IDs, 8 edge cases")
