"""Exercise literal batch staging in a temporary SHA-1 repository."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch
import batch

for k in list(os.environ):
    if k.startswith("GIT_"):
        del os.environ[k]
os.environ["GIT_INDEX_VERSION"] = "2"


def git(*args, alternate=None):
    env = dict(os.environ)
    if alternate:
        env["GIT_INDEX_FILE"] = str(alternate)
    return subprocess.run(["/git/git",*args],capture_output=True,env=env)


def run(p):
    return subprocess.run([sys.executable,batch.__file__,"add","--",*p],capture_output=True)


def compare(p, code=0):
    old = index.read_bytes() if index.exists() else None
    if old is not None:
        oracle.write_bytes(old)
    actual = run(p)
    expected = git("--literal-pathspecs","add","--",*p,alternate=oracle)
    assert actual.returncode == expected.returncode == code, (p,actual,expected)
    assert actual.stdout == expected.stdout == b""
    if code:
        assert index.read_bytes() == old
    else:
        for alt in (None,oracle):
            listing = git("ls-files","--stage","-z",alternate=alt)
            assert not listing.returncode
            if alt is None:
                rows = listing.stdout
            else:
                assert rows == listing.stdout
        clone.write_bytes(index.read_bytes())
        trees = [git("write-tree",alternate=f) for f in (clone,oracle)]
        assert all(t.returncode == 0 for t in trees) and trees[0].stdout == trees[1].stdout


def refuse(p):
    old = index.read_bytes()
    assert run(p).returncode and index.read_bytes() == old


def validate(paths):
    packet = b"".join(len(p).to_bytes(2,"big")+p for p in paths)
    return subprocess.run([batch.HERE.parent/"stagebatch"/"candidate"],input=packet).returncode == 0


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    oracle,clone = root/"oracle",root/"clone"
    (root/"repo").mkdir()
    os.chdir(root/"repo")
    assert not git("init","-q","--object-format=sha1").returncode
    index,lock = Path(".git/index"),Path(".git/index.lock")
    Path("src").mkdir()
    for name in ["lib.rt","Lib.antt"]:
        Path("src",name).write_bytes((batch.HERE/name).read_bytes())
    Path("a.c").write_bytes(b"original")
    compare(["src/lib.rt","a.c","src/Lib.antt"])
    print("PASS stage the batch validator and its specification with a sibling")
    Path("src/lib.rt").unlink()
    Path("a.c").write_bytes(b"\0modified")
    Path("a").mkdir()
    raw = b"a/\xff*"
    Path(os.fsdecode(raw)).write_bytes(b"\xff\0")
    compare([raw,"a.c","src/lib.rt"])
    print("PASS add a raw name, modify a binary file and stage a deletion together")
    names = [f"f{i}" for i in range(16)]
    for name in names:
        Path(name).write_bytes(name.encode())
    compare(names[::-1])
    compare(["a.c"])
    assert validate([b"a"]*1)
    assert validate([b"a.c",b"a/b",b"ab"])
    for paths in [[],[b"x",b"z",b"x"],[b"a",b"a.c",b"a/b"],[b"a/b",b"z",b"a"],
                  [b"x",b".git/x"],[b"a//b"],[b"../x"],[b"x\0z"],
                  [str(i).encode() for i in range(17)]]:
        assert not validate(paths)
    print("PASS 4 Git listings and tree IDs through 16 paths, 9 invalid batches refused")
    Path("f0").unlink()
    Path("f1").write_bytes(b"changed")
    compare(["f0","f1","missing"],128)
    Path("sym").symlink_to("missing")
    refuse(["f0","f1","sym"])
    refuse(["f0","f1","f0"])
    lock.write_bytes(b"held")
    refuse(["f0","f1"])
    assert lock.read_bytes() == b"held"
    lock.unlink()
    previous = index.read_bytes()
    # Model a faulty edit builder that corrupts even its own observation log.
    publish = batch.publish
    def inject(kind):
        def damaged(directory, expected, paths, edits, proposal, captured):
            proposed = dict(batch.rows(proposal))
            old = dict(batch.rows(batch.snapshot(expected)))
            if kind == "drop":
                edits = edits[:1]
                proposed[b"f1"] = old[b"f1"]
            elif kind == "extra":
                edits = edits+[(b"zz",old[b"f2"])]
                proposed[b"zz"] = old[b"f2"]
            elif kind == "substitute":
                edits = [(b"f2",b""), edits[1]]
                proposed[b"f0"] = old[b"f0"]
                del proposed[b"f2"]
            elif kind == "reorder":
                edits = edits[::-1]
            elif kind == "id":
                proposed[b"f1"] = old[b"f2"]
            elif kind == "inject":
                proposed[b"zz"] = old[b"f2"]
            elif kind == "lose":
                del proposed[b"f2"]
            elif kind == "undelete":
                proposed[b"f0"] = old[b"f0"]
            bad = b"".join(i+len(p).to_bytes(2,"big")+p for p,i in sorted(proposed.items()))
            return publish(directory,expected,paths,edits,bad,captured)
        with patch.object(batch,"publish",side_effect=damaged) as gate, patch.object(batch,"install") as write:
            try:
                batch.batch(".",[b"f0",b"f1"])
            except subprocess.CalledProcessError as error:
                assert Path(error.cmd[0]) == batch.HERE.parent/"checkedbatch"/"candidate" and error.returncode == 2
            else:
                raise AssertionError(kind)
            assert gate.call_count == 1 and write.call_count == 0
            assert index.read_bytes() == previous and not lock.exists()
    for fault in ["drop","extra","substitute","reorder","id","inject","lose","undelete"]:
        inject(fault)
    print("PASS 8 injected faults stopped before installation, original index intact")

    # M59 accepts a consistent observation and proposal even with a bad ID.
    tree = bytes.fromhex(git("write-tree",alternate=clone).stdout.decode())
    Path("empty").write_bytes(b"")
    empty = bytes.fromhex(git("hash-object","-w","empty").stdout.decode())
    missing = bytes.fromhex("12"*20)
    corrupt = bytes.fromhex("34"*20)
    dest = Path(".git/objects/34")/("34"*19)
    dest.parent.mkdir(exist_ok=True)
    dest.write_bytes(b"broken stream")
    def substitute(oid, error_type, target=b"f1"):
        def damaged(directory,expected,paths,edits,proposal,captured):
            changes = [(p,oid if p == target else i) for p,i in edits]
            state = dict(batch.rows(proposal))
            if oid:
                state[target] = oid
            else:
                del state[target]
            bad = b"".join(i+len(p).to_bytes(2,"big")+p for p,i in sorted(state.items()))
            return publish(directory,expected,paths,changes,bad,captured)
        with patch.object(batch,"publish",side_effect=damaged), patch.object(batch,"guard",wraps=batch.guard) as guard, patch.object(batch,"install") as write:
            try:
                batch.batch(".",[b"f0",b"f1"])
            except error_type as error:
                if isinstance(error,subprocess.CalledProcessError):
                    assert Path(error.cmd[0]) == batch.HERE/"candidate" and error.returncode == 2
            else:
                raise AssertionError(oid)
            assert guard.call_count == 1 and write.call_count == 0
            assert index.read_bytes() == previous and not lock.exists()
    other = dict(batch.rows(batch.snapshot(previous)))[b"f2"]
    for oid in [other,empty,tree]:
        substitute(oid,subprocess.CalledProcessError)
    substitute(missing,FileNotFoundError)
    substitute(corrupt,batch.zlib.error)
    substitute(empty,ValueError,b"f0")
    substitute(b"",ValueError)
    print("PASS 7 consistent substitutions passed M59 and stopped before installation")
    dest.unlink()
    original = batch.install
    def compete(*args):
        assert index.read_bytes() == previous
        Path("extra").write_bytes(b"winner")
        assert not git("add","extra").returncode
        winner = index.read_bytes()
        try:
            return original(*args)
        finally:
            assert index.read_bytes() == winner
    with patch.object(batch,"install",side_effect=compete) as install:
        try:
            batch.batch(".",[b"f0",b"f1"])
        except ValueError:
            pass
        else:
            raise AssertionError("stale")
        assert install.call_count == 1 and not lock.exists()
    print("PASS late errors preserve the index, one installation attempt loses to Git")
    oid = git("rev-parse",":extra").stdout.strip()
    count = git("ls-files","-z").stdout.count(b"\0")
    for i in range(128-count):
        assert not git("update-index","--add","--cacheinfo","100644",oid,f"pad{i}").returncode
    Path("overflow").write_bytes(b"x")
    refuse(["f1","overflow"])
    print("PASS late overflow at 128 entries leaves the first edit unpublished")
    Path("f1").write_bytes(b"")
    Path("f2").write_bytes(b"x"*9999)
    compare(["f1","f2"])
    print("PASS fifth Git comparison stages empty and 9999-byte files together")
