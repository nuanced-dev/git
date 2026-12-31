"""Verify a recovered package in a stable, private loose repository."""
from pathlib import Path
import subprocess

from ancestorinstall.files import history
from exportreceipt.files import manifest, packet
from indexreceipt.files import collect, fields, observe, observed


def verify(gitdir, branch, tip, depth, pin, baseline):
    if len(pin)!=40:
        raise ValueError("expected full commit ID")
    root = Path(gitdir).parent/"out"
    chain, selected = history(Path(gitdir)/"objects",tip,depth)
    data, refs, installed = collect(gitdir,branch,selected)
    # Insert the checked chain between the branch fields and the selected commit.
    offset = 24+len(installed)+len(fields(*refs,branch))
    rows = manifest(root)
    payload = pin+packet(baseline)+packet(rows)+data[:offset]+chain+data[offset:]
    subprocess.run([Path(__file__).with_name("candidate")],input=payload,check=True,timeout=120)
    if manifest(root)!=rows or observed(gitdir)!=installed or observe(gitdir,branch)!=refs:
        raise ValueError("export, index or refs changed")
