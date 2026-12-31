"""Verify a recovered package in a stable, private loose repository."""
from pathlib import Path
import subprocess

from ancestorinstall.files import history
from exportreceipt.files import manifest, packet
from indexreceipt.files import collect, fields, observe, observed


def capture(gitdir, branch, tip, depth, pin, baseline, package):
    if len(pin)!=40:
        raise ValueError("expected full commit ID")
    root = Path(gitdir).parent/"out"
    chain, selected = history(Path(gitdir)/"objects",tip,depth)
    data, refs, installed = collect(gitdir,branch,selected)
    # Insert the checked chain between the branch fields and the selected commit.
    offset = 24+len(installed)+len(fields(*refs,branch))
    rows = manifest(root)
    inputs = manifest(package)
    build = [(p[4:],body) for p,body in inputs]
    payload = pin+packet(baseline)+packet(rows)+packet(build)+data[:offset]+chain+data[offset:]
    subprocess.run([Path(__file__).parent.parent/"buildinputs"/"candidate"],input=payload,check=True,timeout=120)
    if manifest(package)!=inputs or manifest(root)!=rows or observed(gitdir)!=installed or observe(gitdir,branch)!=refs:
        raise ValueError("build inputs, export, index or refs changed")
    return payload


def roster(rows):
    return bytes([len(rows)]) + b"".join(
        len(key).to_bytes(2,"big")+len(body).to_bytes(4,"big")+key+body
        for key, body in rows)


def verify(payload, later, second, again, copied, reference, replay, final_copy, current, binary, verdict, tools, saved, role, approvals, pins):
    if len(pins)!=6 or any(len(pin)!=40 for pin in pins):
        raise ValueError("six full commit IDs required")
    if len(approvals)!=6:
        raise ValueError("six approval manifests required")
    prefix = b"".join(packet(rows) for rows in approvals)
    header = b"".join(len(data).to_bytes(4,"big")+data for data in (binary,verdict))
    subprocess.run([Path(__file__).with_name("candidate")],input=b"".join(pins)+prefix+roster(tools)+roster(saved)+fields(role)+header+len(second).to_bytes(4,"big")+second+packet(current)+packet(final_copy)+packet(replay)+packet(reference)+packet(copied)+packet(again)+fields(*later)+payload,
                   check=True,timeout=120)
