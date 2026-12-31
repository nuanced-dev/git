"""Cross-check a typed source manifest against Git and independent loose frames."""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import zlib


def packet(*groups):
    return b''.join(bytes([len(group)]) + b''.join(
        len(field).to_bytes(2, 'big') + field for row in group for field in row)
        for group in groups)


def expect(data, ok=False):
    result = subprocess.run(['./candidate'], input=data, capture_output=True)
    assert (result.returncode, result.stdout, result.stderr) == (0 if ok else 2, b'', b''), result


with tempfile.TemporaryDirectory() as tmp:
    repo = Path(tmp)
    env = dict(HOME=tmp, GIT_CONFIG_NOSYSTEM='1', GIT_EXEC_PATH='/git', PATH='/git:/usr/bin:/bin')

    def git(*args, data=b''):
        return subprocess.check_output(['/git/git', *args], cwd=repo, env=env, input=data)

    def frame(oid):
        name = oid[:2] + b'/' + oid[2:]
        raw = zlib.decompress((repo / '.git/objects' / name.decode()).read_bytes())
        digest = hashlib.sha1(raw).hexdigest().encode()
        assert oid == digest
        return name, digest, raw

    def snapshot(files):
        for p, body in files:
            path = repo / os.fsdecode(p)
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(body)
        git('add', '-A')
        tree = git('write-tree').strip()
        ids = []
        for row in git('ls-tree', '-rz', tree)[:-1].split(b'\0'):
            meta, path = row.split(b'\t', 1)
            mode, kind, oid = meta.split()
            assert (mode, kind) == (b'100644', b'blob')
            ids.append((path, oid))
        bodies = [(path, git('cat-file', 'blob', oid)) for path, oid in ids]
        frames = [frame(oid) for _, oid in ids]
        assert files == bodies
        expect(packet(ids, bodies, frames), True)
        return ids, bodies, frames

    git('init', '-q', '--template=', '--object-format=sha1', '-b', 'main')
    old, new = [snapshot([(b'a', b''), (b'b', b''), (b'src/\xff\t', b'\0'+v),
                          (b'z', b'end')]) for v in (b'1', b'2')]
    print('PASS two Git snapshots with empty, shared and binary blobs')
    for ids, files, frames in (old, new):
        expect(packet(ids, files[:-1]+[(b'z', b'end!')], frames))
    print('PASS same hidden edit in both revisions refused')
    a, b, c = new
    for group in range(3):
        for change in (lambda x: x[:-1], lambda x: x+[x[-1]], lambda x: x[::-1]):
            groups = list(new)
            groups[group] = change(groups[group])
            expect(packet(*groups))
    expect(packet(a, old[1], c))
    expect(packet(a, b, old[2]))
    expect(packet(a, old[1], old[2]))
    expect(packet(a, b[:-1]+[(b'zz', b'end')], c))
    expect(packet(a, b, c[:-1]+[(c[-1][0], c[-1][1], c[-1][2][:-1]+b'!')]))
    tree = git('write-tree').strip()
    witness = frame(tree)
    expect(packet([(b't', tree)], [(b't', git('cat-file', 'tree', tree))], [witness]))
    expect(packet([], [], []))
    expect(packet(*new)+b'!')
    expect(packet(*new)[:-1])
    print('PASS 18 alignment, object type and packet faults refused')
    # A stale digest is indistinguishable from an honest digest inside the theorem.
    name, digest, raw = c[-1]
    altered = raw[:-1]+b'!'
    forged = b[:-1]+[(b'z', b'en!')]
    expect(packet(a, forged, c[:-1]+[(name, digest, altered)]), True)
    fresh = hashlib.sha1(altered).hexdigest().encode()
    expect(packet(a, forged, c[:-1]+[(name, fresh, altered)]))
    print('PASS stale digest accepted, recomputed digest refused')
    big = sorted(b + [(f'x{i:03}'.encode(), bytes([i])*9999) for i in range(124)])
    ids, files, frames = snapshot(big)
    expect(packet(ids+[(b'zz', ids[-1][1])], files+[(b'zz', b'end')], frames+[frames[-1]]))
    print('PASS 128 Git files accepted and 129 refused')
