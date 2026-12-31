"""Remove only a stage-zero entry from a private standalone index."""
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from indexupdate.update import snapshot
from indexinstall.install import install, read_index, LOCK, owns

DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def unchanged(gitdir, expected):
    directory = os.open(gitdir,DIR)
    try:
        fd = os.open(LOCK,os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600,dir_fd=directory)
        try:
            identity = os.fstat(fd)
            try:
                if read_index(directory) != expected:
                    raise ValueError("stale snapshot")
                return b"unchanged"
            finally:
                if owns(directory,identity):
                    os.unlink(LOCK,dir_fd=directory)
        finally:
            os.close(fd)
    finally:
        os.close(directory)


def remove(gitdir, expected, path):
    if len(path) > 4094:
        raise ValueError("oversized path")
    before = snapshot(expected)
    packet = len(path).to_bytes(2,"big")+path+before
    result = subprocess.run([HERE/"candidate"],input=packet,capture_output=True,check=True)
    if result.stdout == before:
        return unchanged(gitdir,expected)
    return install(gitdir,expected,result.stdout)


if __name__ == "__main__":
    if len(sys.argv) != 5 or sys.argv[1:4] != ["update-index","--force-remove","--"]:
        sys.exit(2)
    try:
        fd = os.open(".git",DIR)
        try:
            expected = read_index(fd)
        finally:
            os.close(fd)
        remove(".git",expected,os.fsencode(sys.argv[-1]))
    except (ValueError,OSError,subprocess.CalledProcessError):
        sys.exit(2)
