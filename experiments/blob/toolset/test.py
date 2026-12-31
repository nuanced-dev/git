"""Compare a complete set with retained verdicts in a disposable workspace."""
from pathlib import Path
import struct
import subprocess

root = Path.cwd().parent
names = "checkoutall branchinstall treeindexwrite checkoutfile indexsnapshot looseread".split()


def read(filename):
    return [(name.encode(),(root/name/filename).read_bytes()) for name in names]


def packet(rows):
    return bytes([len(rows)])+b"".join(
        struct.pack(">HI",len(name),len(body))+name+body for name,body in rows)


def run(data,accept=False):
    result = subprocess.run([root/"toolset/candidate"],input=data,capture_output=True,timeout=30)
    assert (result.returncode,result.stdout)==(0 if accept else 2,b""),result.stderr[:200]


def check(left,right,accept=False):
    run(packet(left)+packet(right),accept)


xs = read("candidate")
ys = read("candidate.verdict")
check(xs,ys,True)
print("PASS all six named executables matched the retained verdict set")
for i,(name,body) in enumerate(xs):
    def replace(row):
        return xs[:i]+[row]+xs[i+1:]

    short = xs[:i]+xs[i+1:]
    check(short,ys)
    check(xs,short)
    check(short,short)
    duplicate = replace(xs[(i+1)%6])
    check(duplicate,duplicate)
    renamed = replace((name+b"x",body))
    check(renamed,renamed)
    empty = replace((name,b""))
    check(empty,empty)
    check(replace((name,xs[(i+1)%6][1])),ys)
    check(replace((name,body[:-1])),ys)
    check(replace((name,body[:-1]+bytes([body[-1]^1]))),ys)
print("PASS 18 omissions refused including six shared omissions")
print("PASS 18 coordinated duplicates, renames and empty bodies refused")
print("PASS 18 crossed, truncated or modified executables refused")
for i in range(6):
    for j in range(i+1,6):
        reordered = xs.copy()
        reordered[i],reordered[j] = reordered[j],reordered[i]
        check(reordered,reordered)
check([],[])
check(xs+xs[:1],ys+ys[:1])
print("PASS all 15 shared pair swaps, empty set and extra row refused")
alt = (root/"alternate").read_bytes()
assert alt!=xs[-1][1]
check(xs[:-1]+[(xs[-1][0],alt)],ys)
print("PASS fresh build of the same reader refused under the original verdict")
limit = [(n,bytes([i])*1048576) for i,(n,_) in enumerate(xs)]
check(limit,limit,True)
large = limit[:-1]+[(limit[-1][0],limit[-1][1]+b"x")]
check(large,large)
data = packet(xs)+packet(ys)
for malformed in (b"",data[:5],data[:-1],data+b"x",b"\x01\x00\x00"+b"\xff"*4):
    run(malformed)
print("PASS six 1 MiB bodies accepted, overflow and five malformed packets refused")
# Document the reliance on independently retained verdicts.
changed = xs[:-1]+[(xs[-1][0],alt)]
check(changed,changed,True)
print("PASS replacing both bytes and verdict under a fixed name still passes")
check(read("candidate"),ys,True)
