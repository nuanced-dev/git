"""Exhaust every single-byte change to one minimal body in each mode."""
import subprocess


def check(mode, flag):
    # The only permitted changes in a minimal record are another valid
    # one-byte name or any byte of the ID. A missing delimiter cannot
    # leave 20 bytes for the ID, even if the ID itself contains a NUL.
    original = mode + b"a\0" + bytes(range(20))
    accepted = rejected = 0
    for pos, old in enumerate(original):
        for new in range(256):
            if new == old:
                continue
            body = original[:pos] + bytes([new]) + original[pos+1:]
            valid = pos >= len(mode) + 2 or (pos == len(mode) and new not in (0, 47))
            expected = (0, bytes([flag, 1, body[len(mode)]]) + body[-20:]) if valid else (2, b"")
            result = subprocess.run(["./reader"], input=body, capture_output=True)
            if (result.returncode, result.stdout) != expected:
                raise SystemExit(f"{body.hex()} at {pos}: expected {expected!r}, got {result!r}")
            accepted += valid
            rejected += not valid
    print(f"PASS {mode.strip().decode()} single-byte changes: {accepted} accepted, {rejected} rejected", flush=True)


check(b"40000 ", 1)
check(b"100644 ", 0)
