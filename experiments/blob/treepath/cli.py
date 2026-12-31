"""Literal TREE:path resolution in a stable, trusted loose SHA-1 store."""
import os
from pathlib import Path
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from looseread.read import read


def resolve(objects, request):
    oid, sep, path = request.partition(b":")
    parts = path.split(b"/")
    if len(oid)!=40 or not sep or len(parts)>16:
        raise ValueError("expected full tree ID and literal path")
    directory = True
    for part in parts:
        if not directory or not 1<=len(part)<=255 or part in (b".",b".."):
            raise ValueError("invalid component")
        kind,body = read(objects,oid)
        if kind!=b"tree":
            raise ValueError("expected tree")
        packet = bytes([len(part)])+part+body
        result = subprocess.run([HERE/"candidate"],input=packet,stdout=subprocess.PIPE,check=True).stdout
        if len(result)!=41 or result[0]>1:
            raise ValueError("bad kernel output")
        directory,oid = bool(result[0]),result[1:]
    return directory,oid


def main(args):
    if len(args)!=5 or args[0]!="--git-dir" or not args[1]:
        return 2
    objects = Path(args[1])/"objects"
    try:
        directory,oid = resolve(objects,os.fsencode(args[4]))
        if args[2:4]==["rev-parse","--verify"]:
            output = oid+b"\n"
        elif args[2:4]==["cat-file","blob"] and not directory:
            kind,output = read(objects,oid)
            if kind!=b"blob":
                return 128
        else:
            return 128
    except (OSError,ValueError,zlib.error,subprocess.CalledProcessError):
        return 128
    sys.stdout.buffer.write(output)
    return 0


if __name__=="__main__":
    sys.exit(main(sys.argv[1:]))
