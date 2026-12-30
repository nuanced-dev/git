"""Turn demo.sh output into a paced terminal recording, with no dependencies."""
import json
import sys
import textwrap

lines = sys.stdin.read().splitlines()
sections = ["Git oracle", "Proof build", "Byte count", "Change the units",
            "Restored proof", "Blob decode"]
events = []
for line in lines:
    if line.startswith(tuple(sections)):
        events.append([])
    events[-1].append(line)
assert len(events) == len(sections)
print(json.dumps(dict(version=2, width=116, height=18, title="Verified Git | bounded object codecs")))
for start, page in zip([0,5,11,19,27,32], events):
    title = page[0]
    rows = [part for row in page[1:] for part in textwrap.wrap(row, width=112)]
    assert len(rows) <= 14
    screen = "\033[2J\033[H\033[1;36m" + title + "\033[0m\r\n\r\n" + "\r\n".join(rows)
    print(json.dumps([start, "o", screen]))
print(json.dumps([42, "o", "\r\n"]))
