"""Independent framing oracle and SHA-1 stdin adapter, run inside Linux."""
import hashlib
import random
import subprocess
import sys
import tempfile
from pathlib import Path

GIT = ["/git/git", "hash-object", "--stdin"]


def candidate(data, executable):
    p = subprocess.run([executable], input=data, capture_output=True)
    if p.returncode:
        return p.returncode, p.stderr, b""
    return 0, hashlib.sha1(p.stdout).hexdigest().encode() + b"\n", p.stdout


def cases(full):
    yield b""
    yield b"abc"
    yield b"This is an example"
    yield b"\x00\xff\n\x80\x00"
    yield bytes(range(256))
    rng = random.Random(0xB10B)
    for n in [1, 8, 9, 10, 11, 98, 99, 100, 101, 998, 999, 1000, 1001, 9998, 9999]:
        yield rng.randbytes(n)
    for _ in range(100):
        yield rng.randbytes(rng.randrange(10000))
    if full:
        for n in range(10000):
            yield rng.randbytes(n)


def compare(full, mutant):
    with tempfile.TemporaryDirectory() as cwd:
        inputs = [b"0123456789"] if mutant else cases(full)
        for i, data in enumerate(inputs, 1):
            git = subprocess.run(GIT, cwd=cwd, input=data, capture_output=True, check=True)
            rc, oid, actual = candidate(data, "./mutant" if mutant else "./candidate")
            expected = b"blob %d\0" % len(data) + data
            if (rc, oid, actual) != (git.returncode, git.stdout, expected):
                print(f"FAIL case={i} n={len(data)} status={rc} Git={git.stdout!r} adapter={oid!r}")
                print(f"expected={expected[:12]!r} actual={actual[:12]!r}")
                if mutant and len(data) == 10 and rc == 0 and oid != git.stdout and actual == b"blob 11\0" + data:
                    print("Detected ten-byte corruption")
                    return
                raise SystemExit(1)
            if i <= 120 and not mutant:
                cli = subprocess.run([sys.executable, __file__, *GIT[1:]],
                                     input=data, capture_output=True)
                if (cli.returncode, cli.stdout) != (git.returncode, git.stdout):
                    raise SystemExit(f"CLI mismatch at case {i}: {cli!r}")
            if i <= 3 or len(data) in (9, 10, 99, 100, 999, 1000, 9999):
                print(len(data), actual[:actual.index(0)+1], oid.decode().strip(), flush=True)
        if mutant or any(Path(cwd).iterdir()):
            raise SystemExit("negative control failed")
        bad = subprocess.run([sys.executable, __file__, *GIT[1:]],
                             input=bytes(10000), capture_output=True)
        if bad.returncode != 2 or bad.stdout:
            raise SystemExit(f"unexpected rejection: {bad!r}")
        print(f"PASS {i} exact frames and adapter IDs/status vs Git, 120 CLI checks, empty cwd, rejected 10000.")


if __name__ == "__main__":
    if sys.argv[1:] == ["hash-object", "--stdin"]:
        status, output, _ = candidate(sys.stdin.buffer.read(), "./candidate")
        if status:
            sys.stderr.buffer.write(output)
            sys.exit(status if status > 0 else 1)
        sys.stdout.buffer.write(output)
    else:
        compare("--full" in sys.argv, "--mutant" in sys.argv)
