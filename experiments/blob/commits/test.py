import hashlib
import random
import subprocess

rng = random.Random(53)
tree, a, b = [rng.randbytes(20).hex().encode() for _ in range(3)]
author = b"A Name <a@example.org> 1234567890 -0800"
committer = b"Z Name <z@example.org> 1234567891 +0530"

def wire(parents, msg, who=author):
    return (tree + bytes([len(parents)]) + b"".join(parents)
            + bytes([len(who)]) + who + bytes([len(committer)]) + committer + msg)

def check(parents, msg):
    expected = b"tree " + tree + b"\n"
    for p in parents:
        expected += b"parent " + p + b"\n"
    expected += b"author " + author + b"\ncommitter " + committer + b"\n\n" + msg
    body = subprocess.check_output(["./candidate"], input=wire(parents,msg))
    assert body == expected
    git = subprocess.check_output(["/git/git","hash-object","-t","commit","--stdin"], input=body)
    assert git == hashlib.sha1(b"commit %d\0"%len(body)+body).hexdigest().encode()+b"\n"
    return git

for parents in [[], [a], [a,b], [b,a]]:
    for msg in [b"", b"abc", b"\n", b"line one\n\nline two\n", b"\xff", rng.randbytes(250).replace(b"\0", b"X")]:
        check(parents,msg)
assert check([a,b], b"merge") != check([b,a], b"merge")
room = 9999 - 66 - len(author) - len(committer)
check([], b"x"*room)
for invalid in [wire([],b"\xff\0"), b"", tree, b"G"*40+b"\0", wire([a,a,b],b""), wire([], b"", b"a\nb"),
                wire([], b"", b""), wire([], b"", b"\0"), wire([],b"x"*(room+1))]:
    p = subprocess.run(["./candidate"], input=invalid, capture_output=True)
    assert (p.returncode,p.stdout) == (2,b"")
print("PASS 27 commit bodies and Git IDs, parent order, 9999 bytes, 9 rejections")
bad = (b"tree " + tree + b"\nauthor " + author + b"\ncommitter " + committer + b"\n\n\xff\0")
git = subprocess.run(["/git/git","hash-object","-t","commit","--stdin"], input=bad, capture_output=True)
assert git.returncode == 128 and b"nulInCommit" in git.stderr
print("PASS compiled Git independently rejects NUL message with nulInCommit")
