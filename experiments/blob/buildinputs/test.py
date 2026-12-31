"""Rebuild the verifier after publishing two generations of the actual package against independent Git."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

for k in list(os.environ):
    if k.startswith("GIT_"):
        del os.environ[k]
os.environ.update(GIT_EXEC_PATH="/git",GIT_CONFIG_GLOBAL="/dev/null",
                  GIT_CONFIG_NOSYSTEM="1",GIT_INDEX_VERSION="2")
for role in ("AUTHOR","COMMITTER"):
    for key,value in (("NAME","Test"),("EMAIL","test@example.org"),("DATE","1117148400 +0000")):
        os.environ[f"GIT_{role}_{key}"] = value
here = Path.cwd()
files = ["src/lib.rt","specs/Lib.antt","proofs/Lib.antt","proofs/Invariants.antt",
         "main.rs","BUILD.bazel","check.sh","test.py"]
sources = {f:(here/f).read_bytes() for f in files}
isolated = {**os.environ,"PATH":"/nonexistent"}
isolated.pop("GIT_EXEC_PATH")


def git(root,*args):
    return subprocess.run(["/git/git",*args],cwd=root,capture_output=True,check=True).stdout


def candidate(script,*args):
    return subprocess.run([sys.executable,here.parent/script,*args],cwd=repo,
                          capture_output=True,check=True,env=isolated,timeout=120).stdout


def stage(items):
    for name,body in items.items():
        for root in (repo,oracle):
            file = root/name
            if body is None:
                file.unlink()
                continue
            file.parent.mkdir(exist_ok=True,parents=True)
            file.write_bytes(body)
            file.chmod(0o644)
    candidate("blobguard/batch.py","add","--",*items)
    git(oracle,"--literal-pathspecs","add","--",*items)


def graph(root,oid):
    result = {}
    for row in git(root,"rev-list","--objects",oid).splitlines():
        obj = row.split()[0]
        kind = git(root,"cat-file","-t",obj).strip()
        result[obj] = (kind,git(root,"cat-file",kind,obj))
    return result


def check(parent,label,expected):
    output = candidate("advance/publish.py","main",parent,label)
    tree = git(oracle,"write-tree").strip()
    args = ["-p",parent] if parent else []
    assert output == git(oracle,"commit-tree",tree,*args,"-m",label)
    oid = output.strip()
    git(oracle,"update-ref","refs/heads/main",oid,parent or b"0"*40)
    for root in (repo,oracle):
        assert git(root,"rev-parse","HEAD") == output
        assert (root/".git/HEAD").read_bytes() == b"ref: refs/heads/main\n"
    assert git(repo,"ls-files","--stage","-z") == git(oracle,"ls-files","--stage","-z")
    objects = graph(repo,b"HEAD")
    assert objects == graph(oracle,b"HEAD")
    print(f"{label:6}  {len(expected)} files  {len(objects):2} objects  HEAD {oid[:12].decode()}")


def packet(rows):
    return bytes([len(rows)])+b"".join(len(p).to_bytes(2,"big")+len(b).to_bytes(2,"big")+p+b
                                       for p,b in rows)


def challenge(binary,original,recovered,listing,tag,other):
    def run(left,right,status,raw=None,version=tag,changes=report):
        if raw is None:
            raw = b"".join(p+b"\0" for p,_ in left)
        p = subprocess.run([binary],input=bytes([version])+len(changes).to_bytes(2,"big")+changes+packet(left)+packet(right)+raw,capture_output=True,env=isolated)
        assert p.returncode == status and not p.stdout, (p.returncode,p.stderr[:100])
    run(original,recovered,0,listing)
    for bad in (b"",report[:-1],report[17:],report[17:]+report[:17],
                report.replace(b"M",b"A"),report+b"D\0extra\0"):
        run(original,recovered,2,listing,changes=bad)
    run(original,recovered,2,listing,3-tag)
    run(original,other,2,listing)
    for bad in (listing[:-1],listing+b"extra\0",b"obsolete\0"+listing,listing.replace(b"\0",b"\n"),b""):
        run(original,recovered,2,bad)
    path,body = recovered[0]
    run(original,original,2)
    run(original,[(b"bad/"+path[4:],body)]+recovered[1:],2)
    for bad in (recovered[:-1],recovered[::-1],recovered+recovered[:1],
                [(path+b"x",body)]+recovered[1:],[(path,body+b"x")]+recovered[1:]):
        run(original,bad,2)
    for bad in ([],original[::-1],original[:1]*2,[(b"../x",b"")],[(b".git/x",b"")],
                [(b"x",b"x"*10000)],[(b"%03d"%i,b"") for i in range(129)]):
        run(bad,[(b"out/"+p,b) for p,b in bad],2)
    run([(b"x",bytes(9999))],[(b"out/x",bytes(9999))],0)


def manifest(root):
    result = []
    for file in sorted((root/"out").rglob("*")):
        assert not file.is_symlink()
        if not file.is_dir():
            assert file.is_file()
            result.append((os.fsencode(file.relative_to(root)),file.read_bytes()))
    return sorted(result)


with tempfile.TemporaryDirectory() as tmp:
    repo,oracle = Path(tmp)/"candidate",Path(tmp)/"oracle"
    subprocess.run([sys.executable,here.parent/"initrepo/init.py","init","-b","main",repo.name],
                   cwd=tmp,check=True,env=isolated)
    git(tmp,"init","-q","--template=","-b","main","--object-format=sha1",oracle.name)
    git(oracle,"config","core.logAllRefUpdates","false")
    first = sources.copy()
    for name,pattern in (("src/lib.rt",b"tag == 2"),("specs/Lib.antt","tag ≡ 2".encode())):
        key = name
        assert first[key].count(pattern) == 1
        first[key] = first[key].replace(pattern,pattern[:-1]+b"1")
    trusted = sorted((p.encode(),b) for p,b in first.items())
    stage(first)
    check(b"","root",first)
    parent = candidate("headref/head.py",".git").strip()
    stage({k:v for k,v in sources.items() if v != first[k]})
    check(parent,"child",sources)
    git(repo,"fsck","--strict","--no-dangling")
    print("PASS both complete Git histories match and strict fsck passes")
    for root in (repo,oracle):
        (root/"src/lib.rt").write_bytes(b"broken")
        (root/"extra.rt").write_bytes(b"untracked")
    report = candidate("chaindiff/diff.py","HEAD~1")
    assert report == git(oracle,"diff","--no-renames","--name-status","-z","HEAD~1","HEAD","--")
    assert report == b"M\0specs/Lib.antt\0M\0src/lib.rt\0"
    print("PASS HEAD~1 to HEAD matches Git exactly, specs/Lib.antt and src/lib.rt modified")
    workspace = Path("/rt/rattle")
    codes, snapshots, indexes = [], [], []
    for tag,expected,other in [(1,first,sources),(2,sources,first)]:
        selector = f"HEAD~{2-tag}"
        for root in (repo,oracle):
            (root/".git/index").unlink()
        depth = 2-tag
        tip = candidate("headref/head.py",".git").strip()
        pin = git(oracle,"rev-parse",selector).strip()
        assert pin == (parent if depth else tip)
        result = candidate("ancestorinstall/files.py",".git",tip,str(depth))
        assert result == git(oracle,"read-tree",selector) == b""
        assert git(repo,"ls-files","--stage","-z") == git(oracle,"ls-files","--stage","-z")
        flags = ["checkout-index","--prefix=out/","--all"]
        assert candidate("checkoutall/export.py",*flags) == git(oracle,*flags) == b""
        original = sorted((p.encode(),b) for p,b in expected.items())
        listing = git(oracle,"ls-tree","-rz","--name-only",selector)
        assert listing == b"".join(p+b"\0" for p,_ in original)
        recovered = manifest(repo)
        snapshots.append((original,recovered,listing))
        assert recovered == manifest(oracle) == [(b"out/"+p,b) for p,b in original]
        from ancestorbuild.files import verify

        def receipt(target=pin,baseline=original,steps=depth,accept=False):
            try:
                verify(repo/".git",b"main",tip,steps,target,baseline)
            except subprocess.CalledProcessError as exc:
                assert not accept and exc.returncode == 2
            else:
                assert accept

        receipt(accept=True)
        tree = git(oracle,"rev-parse",selector+"^{tree}").strip()
        alternate = git(oracle,"commit-tree",tree,"-m","other history").strip()
        assert alternate != pin and git(oracle,"rev-parse",alternate+b"^{tree}").strip()==tree
        receipt(target=alternate)
        receipt(target=tip if depth else parent)
        receipt(steps=1-depth)
        receipt(baseline=original[:-1])
        receipt(baseline=original[::-1])
        swapped = sorted((p.encode(),b) for p,b in other.items())
        receipt(baseline=swapped)
        for name in ("src/lib.rt","specs/Lib.antt"):
            (repo/"out"/name).write_bytes(other[name])
        receipt()
        receipt(baseline=swapped)
        for name in ("src/lib.rt","specs/Lib.antt"):
            (repo/"out"/name).write_bytes(expected[name])
        idx = repo/".git/index"
        installed = idx.read_bytes()
        indexes.append(installed)
        idx.write_bytes(installed[:-1]+bytes([installed[-1]^1]))
        receipt()
        idx.write_bytes(installed)
        receipt(accept=True)
        assert manifest(repo) == recovered
        print(f"PASS {selector} rejects a different commit with the same tree")
        print(f"PASS {selector} refuses nine challenges and accepts the restored package")
        print(f"PASS {selector} recovers all 8 files and matches the Git index and export")
        for root in (repo,oracle):
            assert (root/"src/lib.rt").read_bytes() == b"broken"
            (root/"out").rename(root/f"export{tag}")

    from branchtip.tip import observe
    from parentedit.files import part, revision
    from treesources.files import fields

    def committed(oid,root=repo):
        header,data,_ = revision(root/".git/objects",oid)
        return part(header,data)

    child = candidate("headref/head.py",".git").strip()
    root_packet,child_packet = committed(parent),committed(child)

    identity = b"Test <test@example.org> 1117148400 +0000"

    def gate(left,right,changes=report,accept=False,reverse=False,
             baseline=trusted,pair=None,previous=False,branch=b"main",pin=parent,msg=b"child\n",
             author=identity,committer=identity):
        def export(rows):
            return bytes([len(rows)])+b"".join(fields(p,b) for p,b in rows)
        prefix = child_packet+root_packet if reverse else root_packet+child_packet
        if pair is not None:
            prefix = pair
        reference = export(baseline)
        reference += fields(*observe(repo/".git",branch),branch)
        reference += fields(pin)
        reference += fields(msg)
        reference += fields(author,committer)
        data = prefix+export(left)+export(right)+reference+changes
        kernel = "identitybuild" if previous else "treebuild"
        result = subprocess.run([here.parent/kernel/"candidate"],input=data,
                                capture_output=True,env=isolated,timeout=30)
        assert result.returncode == (0 if accept else 2) and not result.stdout

    left,right = (s[1] for s in snapshots)
    gate(left,right,accept=True)
    print("PASS both exports match the approved parent and child before building")
    def hidden(rows):
        return [(p,b+b"!" if p==b"out/main.rs" else b) for p,b in rows]
    gate(hidden(left),hidden(right))
    gate(hidden(left),right)
    gate(left,hidden(right))
    print("PASS matching hidden edits and either one-sided edit refused")
    gate(right,left)
    gate(right,left,reverse=True)
    gate(left[:-1],right)
    gate(left,right[:-1])
    gate(left,right[::-1])
    gate(left,right,report[:-1])
    print("PASS swapped exports, reversal, two omissions, reordering and bad report refused")

    for bad in ([],trusted[:-1],trusted[::-1],trusted+trusted[:1],snapshots[1][0]):
        gate(left,right,baseline=bad)
    print("PASS five incorrect baseline manifests refused")

    git(repo,"update-ref","refs/heads/review",child)
    git(repo,"symbolic-ref","HEAD","refs/heads/review")
    assert git(repo,"symbolic-ref","HEAD").strip() == b"refs/heads/review"
    assert git(repo,"rev-parse","HEAD").strip() == child
    gate(left,right)
    gate(left,right,branch=b"review",accept=True)
    print("PASS same child on review refused when main is expected")
    print("PASS explicitly expecting review accepts the same pair")
    git(repo,"update-ref","--no-deref","HEAD",child)
    assert git(repo,"rev-parse","HEAD").strip() == child
    gate(left,right)
    git(repo,"symbolic-ref","HEAD","refs/heads/main")
    git(repo,"update-ref","refs/heads/main",parent,child)
    assert git(repo,"rev-parse","HEAD").strip() == parent
    gate(left,right)
    print("PASS detached HEAD and stale main refused before compilation")
    git(repo,"update-ref","refs/heads/main",child,parent)
    gate(left,right,accept=True)
    print("PASS restored main points to the reviewed child")

    # Reuse both complete trees with a different parent message.
    def tree_id(oid):
        return git(repo,"rev-parse",oid+b"^{tree}").strip()

    alt = git(repo,"commit-tree",tree_id(parent),"-m","alternate root").strip()
    tip = git(repo,"commit-tree",tree_id(child),"-p",alt,"-m","child").strip()
    assert alt != parent and tip != child
    assert (tree_id(alt),tree_id(tip)) == (tree_id(parent),tree_id(child))
    assert git(repo,"diff","--no-renames","--name-status","-z",alt,tip,"--") == report
    git(repo,"update-ref","refs/heads/main",tip,child)
    assert git(repo,"rev-parse","HEAD^").strip() == alt
    pair = committed(alt)+committed(tip)
    gate(left,right,pair=pair)
    print("PASS identical trees with changed parent fail with original parent ID")
    gate(left,right,pair=pair,pin=alt,accept=True)
    print("PASS supplying the alternate parent ID admits that history")
    git(repo,"update-ref","refs/heads/main",child,tip)
    assert git(repo,"rev-parse","HEAD^").strip() == parent
    for wrong in (b"",parent[:-1],parent+b"0",child,alt):
        gate(left,right,pin=wrong)
    gate(left,right,accept=True)
    print("PASS five incorrect pins refused and original history restored")

    # Change only the child message. Both versions have the same first line.
    replacement = b"child\n\nextra paragraph\n"
    changed = git(repo,"commit-tree",tree_id(child),"-p",parent,
                  "-m","child","-m","extra paragraph").strip()
    header, text = git(repo,"cat-file","commit",child).split(b"\n\n",1)
    assert text == b"child\n" and changed != child
    assert git(repo,"cat-file","commit",changed) == header+b"\n\n"+replacement
    assert git(repo,"diff","--no-renames","--name-status","-z",parent,changed,"--") == report
    git(repo,"update-ref","refs/heads/main",changed,child)
    pair = root_packet+committed(changed)
    gate(left,right,pair=pair)
    print("PASS same subject with extra paragraph refused")
    gate(left,right,pair=pair,msg=replacement,accept=True)
    print("PASS exact replacement message accepts the new child")
    git(repo,"update-ref","refs/heads/main",child,changed)
    for wrong in (b"",b"child",b"child\r\n",b"child\n\n",replacement):
        gate(left,right,msg=wrong)
    gate(left,right,accept=True)
    print("PASS five message mismatches refused and original child restored")

    # Only the Git subprocess creating each alternate child sees the override.
    original_body = git(repo,"cat-file","commit",child)
    for role in ("AUTHOR","COMMITTER"):
        for key,value,edited in (
            ("NAME","Other",identity.replace(b"Test",b"Other")),
            ("DATE","1117148400 +0530",identity.replace(b"+0000",b"+0530")),
        ):
            env = {**os.environ,f"GIT_{role}_{key}":value}
            alt = subprocess.run(["/git/git","commit-tree",tree_id(child),"-p",parent,"-m","child"],
                                 env=env,cwd=repo,check=True,capture_output=True).stdout.strip()
            label = role.lower().encode()+b" "
            assert alt != child
            assert git(repo,"cat-file","commit",alt) == original_body.replace(label+identity,label+edited)
            git(repo,"update-ref","refs/heads/main",alt,child)
            pair = root_packet+committed(alt)
            gate(left,right,pair=pair)
            values = (edited,identity) if role=="AUTHOR" else (identity,edited)
            gate(left,right,pair=pair,author=values[0],committer=values[1],accept=True)
            gate(left,right,pair=pair,author=values[1],committer=values[0])
            git(repo,"update-ref","refs/heads/main",child,alt)
        print(f"PASS {role} name and zone changes refused")
    print("PASS four exact replacements accepted and all four role swaps refused")
    gate(left,right,accept=True)
    print("PASS original child and both original identities restored before builds")

    def mktree(rows):
        return subprocess.run(["/git/git","mktree","-z"],input=rows,cwd=repo,
                              check=True,capture_output=True).stdout.strip()

    empty = mktree(b"")
    def extra(oid):
        listing = git(repo,"ls-tree","-z",oid)
        altered = mktree(listing+b"040000 tree "+empty+b"\tempty\0")
        assert altered != tree_id(oid)
        assert git(repo,"ls-tree","-rz",oid) == git(repo,"ls-tree","-rz",altered)
        return altered

    old_tree,new_tree = extra(parent),extra(child)
    other_parent = git(repo,"commit-tree",old_tree,"-m","root").strip()
    for left_id,right_tree in ((parent,new_tree),(other_parent,tree_id(child)),
                               (other_parent,new_tree)):
        tip = git(repo,"commit-tree",right_tree,"-p",left_id,"-m","child").strip()
        assert git(repo,"diff","--no-renames","--name-status","-z",left_id,tip,"--") == report
        assert git(repo,"cat-file","commit",tip).split(b"\n",2)[2] == original_body.split(b"\n",2)[2]
        git(repo,"update-ref","refs/heads/main",tip,child)
        pair = committed(left_id)+committed(tip)
        gate(left,right,pin=left_id,pair=pair,previous=True,accept=True)
        gate(left,right,pin=left_id,pair=pair)
        git(repo,"update-ref","refs/heads/main",child,tip)
    print("PASS empty directory in child, parent or both leaves Git file lists and diff unchanged")
    print("PASS M111 accepts all three pairs and M113 refuses all three")
    gate(left,right,accept=True)
    print("PASS original pair restored and accepted before compilation")

    for tag,expected,other in [(1,first,sources),(2,sources,first)]:
        original,recovered,listing = snapshots[tag-1]
        swapped = sorted((b"out/"+p.encode(),b) for p,b in other.items())
        with tempfile.TemporaryDirectory(prefix="review_",dir=workspace) as fresh:
            package = Path(fresh)
            shutil.copytree(repo/f"export{tag}",package,dirs_exist_ok=True)
            from buildinputs.files import verify as verify_build
            idx.write_bytes(indexes[tag-1])
            (repo/f"export{tag}").rename(repo/"out")
            pin = parent if tag == 1 else child

            def check_package(accept=False):
                try:
                    verify_build(repo/".git",b"main",child,2-tag,pin,original,package)
                except subprocess.CalledProcessError as exc:
                    assert not accept and exc.returncode == 2
                else:
                    assert accept

            check_package(accept=True)
            impl = package/"src/lib.rt"
            impl.write_bytes(expected["src/lib.rt"]+b"!")
            check_package()
            impl.write_bytes(other["src/lib.rt"])
            spec = package/"specs/Lib.antt"
            spec.write_bytes(other["specs/Lib.antt"])
            check_package()
            impl.write_bytes(expected["src/lib.rt"])
            spec.write_bytes(expected["specs/Lib.antt"])
            extra = package/"extra.rt"
            extra.write_bytes(b"unexpected")
            check_package()
            extra.unlink()
            proof = package/"proofs/Lib.antt"
            proof.unlink()
            check_package()
            proof.write_bytes(expected["proofs/Lib.antt"])
            print(f"PASS v{tag} rejects changed, swapped, extra and missing build files")
            check_package(accept=True)
            subprocess.run(["bash","/tmp/build.sh",f"//{package.name}:candidate"],cwd=workspace,check=True)
            check_package(accept=True)
            print(f"PASS v{tag} all eight package files match before and after compilation")
            (repo/"out").rename(repo/f"export{tag}")
            out = workspace/"bazel-bin"/package.name
            binary = out/"candidate"
            subprocess.run(["sha256sum",binary,out/"candidate.verdict",out/"reviewbuild.theorem"],check=True)
            assert binary.read_bytes() == (out/"candidate.verdict").read_bytes()
            challenge(binary,original,recovered,listing,tag,swapped)
            if tag == 2:
                challenge(here/"candidate",original,recovered,listing,tag,swapped)
            print(f"PASS v{tag} matches its verdict and rejects 27 challenges including v{3-tag}")
            target = Path(tmp)/f"code{tag}"
            subprocess.run(["objcopy","-O","binary","--only-section=.text",binary,target],check=True)
            codes.append(target.read_bytes())
    assert all(codes) and codes[0] != codes[1]
    print("PASS the two recovered executables have distinct machine code")
