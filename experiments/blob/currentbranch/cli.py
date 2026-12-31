"""Read canonical HEAD in a stable SHA-1 repository with direct branch refs."""
import os
from pathlib import Path
import stat
import subprocess
import sys


def current():
    directory = os.open(".git",os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fd = os.open("HEAD",os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW,dir_fd=directory)
        with os.fdopen(fd,"rb") as stream:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise ValueError("expected regular HEAD")
            head = stream.read(81)
    finally:
        os.close(directory)
    return subprocess.check_output([Path(__file__).resolve().with_name("candidate")],input=head)


if __name__=="__main__":
    if sys.argv[1:]!=["branch","--show-current"]:
        sys.exit(2)
    try:
        sys.stdout.buffer.write(current())
    except (ValueError,OSError,subprocess.CalledProcessError):
        sys.exit(128)
