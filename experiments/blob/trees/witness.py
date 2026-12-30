"""Minimal counterexample to testing raw name equality only on neighbors."""
entries = [(b"a", False), (b"a.c", False), (b"a", True)]
names = [n for n, _ in entries]
keys = [n + (b"/" if d else b"\0") for n, d in entries]
assert keys[0] < keys[1] < keys[2]
assert names[0] != names[1] and names[1] != names[2]
assert names[0] == names[2]
print(f"Strict keys {keys!r}, adjacent names differ, repeated raw name {names[0]!r} at 0 and 2")
