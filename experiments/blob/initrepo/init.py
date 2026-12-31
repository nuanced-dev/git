"""Initialize a fresh child of a trusted, stable private directory."""
from pathlib import Path
import os
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def initialize(parent,leaf,branch):
    if not leaf or leaf in (b".",b"..",b".git") or b"/" in leaf or b"\0" in leaf:
        raise ValueError("expected one fresh directory name")
    data = subprocess.run([HERE/"candidate"],input=branch,check=True,capture_output=True).stdout
    if len(data) != 110+len(branch):
        raise ValueError("bad initialization packet")
    root = Path(parent)/os.fsdecode(leaf)
    root.mkdir(mode=0o700)
    gitdir = root/".git"
    gitdir.mkdir(mode=0o700)
    for name in ("objects","objects/info","objects/pack","refs","refs/heads","refs/tags"):
        (gitdir/name).mkdir(mode=0o700)
    for name,content in (("config",data[:93]),("HEAD",data[93:])):
        with (gitdir/name).open("xb") as stream:
            stream.write(content)


if __name__ == "__main__":
    if len(sys.argv) != 5 or sys.argv[1:3] != ["init","-b"]:
        sys.exit(2)
    try:
        initialize(".",os.fsencode(sys.argv[4]),os.fsencode(sys.argv[3]))
    except (OSError,ValueError,subprocess.CalledProcessError):
        sys.exit(2)
