"""Record a real checker run with elapsed times and offline playback."""
import json
from pathlib import Path
import subprocess
import sys
import time

root = Path(__file__).resolve().parents[3]
if sys.argv[1:] not in ([], ["codec"]):
    raise SystemExit("usage: python3 trees/record.py [codec]")
codec = len(sys.argv) > 1
out = root / "experiments/blob/evidence" / ("tree-codec" if codec else "ordering")
out.mkdir(parents=True, exist_ok=True)
events = []
started = time.monotonic()


def event(text):
    events.append([round(time.monotonic() - started, 2), text])
    print(text, flush=True)


def run(label, command):
    event("$ " + " ".join(command))
    with (out / (label + ".log")).open("w") as log:
        with subprocess.Popen(command, cwd=root, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True) as p:
            for line in p.stdout:
                log.write(line.rstrip() + "\n")
                if (line.startswith(("Strict keys", "Checking //", "Comparing ", "PASS ",
                                     "Mutation:", "Compared ", "git version", "INFO: Build completed",
                                     "INFO: Elapsed", "error:", "ERROR: Build did"))
                        or line.startswith("[") and "Checking the theorem of //trees:trees;" in line
                        or line.startswith("[") and "Checking the verdict of //trees" in line
                        or "bazel-bin/trees/" in line and len(line.split()[0]) == 64):
                    event(line.rstrip())
        if p.returncode:
            raise SystemExit(f"{label} failed, see {log.name}")


script = ["bash", "experiments/blob/trees/replay.sh"]
if codec:
    run("negative", script + ["codec-negative"])
    event("Expected proof failure confirmed. Restoring the byte comparison.")
    run("checked", script + ["codec"])
else:
    run("witness", ["python3", "experiments/blob/trees/witness.py"])
    run("negative", script + ["negative"])
    event("Expected proof failure confirmed. Restoring the raw-name comparison.")
    run("checked", script)
event("Done")
(out / "demo.json").write_text(json.dumps(events, indent=2) + "\n")
