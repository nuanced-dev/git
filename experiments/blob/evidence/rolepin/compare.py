"""Read the twelve fresh Linux executables before removing the build workspace."""
from pathlib import Path
import re
import subprocess
import sys

paths = re.findall(r'^\w{64}  (/rt/rattle/bazel-bin/gen_\w+/candidate)$',
                   Path(sys.argv[1]).read_text(), re.M)
assert len(paths) == 12
for p, q in zip(paths, paths[6:]):
    a, b = Path(p).read_bytes(), Path(q).read_bytes()
    differences = {i for i, (x, y) in enumerate(zip(a, b)) if x != y}
    print(p, q, len(a), len(b), len(differences), "different positions in common extent")
    for line in subprocess.check_output(["readelf", "-SW", p], text=True).splitlines():
        m = re.match(r'\s*\[\s*\d+\]\s+(\.\S+)\s+\S+\s+\S+\s+(\w+)\s+(\w+)', line)
        if m:
            offset, size = (int(x, 16) for x in m.groups()[1:])
            changed = {i for i in differences if offset <= i < offset + size}
            if changed:
                print(m[1], len(changed))
                differences -= changed
    print("outside named sections", len(differences))
    for path, data in ((p, a), (q, b)):
        label = Path(path).parent.name + "/main.rs"
        print(label, "at", data.find(label.encode()))
