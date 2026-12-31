"""Exercise the checked policy and filesystem adapter only inside mkdtemp."""
import os
import stat
from pathlib import Path
import subprocess
import tempfile
from unittest.mock import patch

import install as api

for key in list(os.environ):
    if key.startswith("GIT_"):
        del os.environ[key]


def git(*args, data=b"", fail=False):
    result = subprocess.run(["/git/git", *args], input=data, capture_output=True, timeout=30)
    if fail:
        assert result.returncode and b"index.lock" in result.stderr
    else:
        assert result.returncode == 0, result.stderr
    return result.stdout


def refuse(error, fn, *args):
    try:
        fn(*args)
    except error:
        return
    raise AssertionError("unexpected success")


with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    git("init","-q","--object-format=sha1")
    directory = Path(".git")
    index = directory/"index"
    lock = directory/"index.lock"
    text = git("hash-object","-w","--stdin",data=b"blob").strip()
    oid = bytes.fromhex(text.decode())
    first = oid+b"\0\1a"
    second = oid+b"\0\1b"
    a, b = api.render(first), api.render(second)
    assert a != b and len(a) == len(b)

    assert api.install(directory,None,first) == b"install"
    inode = index.stat().st_ino
    assert api.install(directory,a,first) == b"unchanged"
    assert index.stat().st_ino == inode and index.read_bytes() == a
    assert git("ls-files","--stage","-z") == b"100644 "+text+b" 0\ta\0"
    print("PASS create and retry preserve the index inode")

    for expected, desired in [(None,first),(b,first),(b,second)]:
        refuse(ValueError,api.install,directory,expected,desired)
    refuse(ValueError,api.decide,a,a,b[:-1]+bytes([b[-1]^1]))
    assert index.read_bytes() == a and not lock.exists()
    print("PASS stale presence, same-size drift and invalid trailer refused")

    real_decide = api.decide

    def contend(*args):
        assert lock.exists() and index.read_bytes() == a
        git("update-index","--force-remove","a",fail=True)
        refuse(FileExistsError,api.install,directory,a,first)
        assert lock.exists() and index.read_bytes() == a
        return real_decide(*args)

    real_write = os.write

    def interrupt(fd, data):
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            return real_write(fd,data)
        if len(data) == len(b):
            return real_write(fd,data[:7])
        assert lock.read_bytes() == b[:7] and index.read_bytes() == a
        raise InterruptedError("injected after seven bytes")

    with patch.object(api,"decide",contend), patch.object(os,"write",interrupt):
        refuse(InterruptedError,api.install,directory,a,second)
    assert index.read_bytes() == a and not lock.exists()
    print("PASS Git and second writer blocked under exclusive lock")
    print("PASS interrupted write leaves original bytes and no lock")

    for syscall in ("fsync","replace"):
        with patch.object(os,syscall,side_effect=OSError("injected")):
            refuse(OSError,api.install,directory,a,second)
        assert index.read_bytes() == a and not lock.exists()
    lock.write_bytes(b"other")
    refuse(FileExistsError,api.install,directory,a,second)
    assert lock.read_bytes() == b"other"
    lock.unlink()
    lock.symlink_to("index")
    refuse(FileExistsError,api.install,directory,a,second)
    assert lock.is_symlink() and index.read_bytes() == a
    lock.unlink()
    index.rename("saved")
    refuse(ValueError,api.install,directory,a,second)
    index.symlink_to("../saved")
    refuse(OSError,api.install,directory,a,second)
    assert index.is_symlink() and Path("saved").read_bytes() == a
    index.unlink()
    for bad in (b"",a[:-1],a+b"x",bytes(api.LIMIT+1)):
        index.write_bytes(bad)
        refuse(ValueError,api.install,directory,bad,second)
        assert index.read_bytes() == bad and not lock.exists()
    os.replace("saved",index)
    print("PASS pre-rename faults, foreign locks, symlinks and corrupt indexes")

    with patch.object(os,"write",lambda fd,data: real_write(fd,data[:3] if stat.S_ISREG(os.fstat(fd).st_mode) else data)):
        assert api.install(directory,a,second) == b"install"
    assert index.read_bytes() == b and not lock.exists()
    assert git("ls-files","-z") == b"b\0"
    tree = git("write-tree").strip()
    assert git("ls-tree","-z",tree) == b"100644 blob "+text+b"\tb\0"
    print("PASS three-byte writes complete and Git reads replacement tree")
    current = index.read_bytes()
    git("update-index","--force-remove","b")
    latest = index.read_bytes()
    assert current != latest
    refuse(ValueError,api.install,directory,current,first)
    assert index.read_bytes() == latest and not lock.exists()
    print("PASS external Git update preserved on stale retry")

    real_sync = os.fsync

    def fail_directory_sync(fd):
        if stat.S_ISDIR(os.fstat(fd).st_mode):
            raise OSError("directory sync failed")
        real_sync(fd)

    with patch.object(os,"fsync",fail_directory_sync):
        refuse(OSError,api.install,directory,latest,first)
    assert index.read_bytes() == a and not lock.exists()
    assert api.install(directory,a,first) == b"unchanged"
    print("PASS directory sync error after rename requires rereading the index")
