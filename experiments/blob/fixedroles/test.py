"""Recover six tools twice and run the second generation against Git."""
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
files = ["src/lib.rt","specs/Lib.antt","proofs/Lib.antt","proofs/Invariants.antt","export.py",
         "main.rs","BUILD.bazel","check.sh","test.py"]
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


def manifest(root):
    result = []
    for file in sorted((root/"out").rglob("*")):
        assert not file.is_symlink()
        if not file.is_dir():
            assert file.is_file()
            result.append((os.fsencode(file.relative_to(root)),file.read_bytes()))
    return sorted(result)


from setbuild.files import verify as previous
from rolebuild.files import verify as approved
from rolepin.files import verify as pinned
from fixedroles.files import capture, verify, observe, manifest as scan


def inputs(package):
    return [(p[4:],body) for p,body in scan(package)]


def compile_copy(package, generation):
    workspace = Path("/rt/rattle")
    subprocess.run(["bash","/tmp/build.sh",f"//{package.name}:candidate"],cwd=workspace,check=True)
    out = workspace/"bazel-bin"/package.name
    binary = out/"candidate"
    verdict = out/"candidate.verdict"
    subprocess.run(["sha256sum",binary,verdict,out/(name+".theorem")],check=True)
    replay = here.parent/(generation+"_"+name)
    shutil.copytree(package,replay)
    rows = inputs(replay)
    assert rows == baseline
    if generation=="first":
        replays[name] = rows
    else:
        final_copies[name] = rows
    verdicts[replay] = verdict.read_bytes()
    shutil.copy2(binary,replay/"candidate")
    assert binary.read_bytes()==verdict.read_bytes()==(replay/"candidate").read_bytes()
    code = replay/"code"
    subprocess.run(["objcopy","-O","binary","--only-section=.text",binary,code],check=True)
    assert code.stat().st_size>0
    return replay


def recover(prefix):
    (repo/".git/index").unlink()
    if prefix:
        helper = here.parent/"treeindexwrite/candidate"
        rebuilt = here.parent/"first_treeindexwrite/candidate"
        if not (helper.parent/"original").exists():
            helper.rename(helper.parent/"original")
        else:
            assert helper.samefile(rebuilt)
            helper.unlink()
        try:
            candidate(prefix+"branchinstall/files.py",".git","main",pin)
        except subprocess.CalledProcessError as error:
            assert error.returncode==2
        else:
            raise AssertionError("installer bypassed the missing encoder")
        assert not (repo/".git/index").exists() and not (repo/".git/index.lock").exists()
        os.link(rebuilt,helper)
        assert helper.samefile(rebuilt)
        print(f"PASS {name} missing encoder refused with no index or lock")
    assert candidate(prefix+"branchinstall/files.py",".git","main",pin)==b""
    assert git(repo,"ls-files","--stage","-z")==git(oracle,"ls-files","--stage","-z")
    if prefix:
        for tool in ("indexsnapshot","checkoutfile","looseread"):
            helper = here.parent/tool/"candidate"
            rebuilt = here.parent/("first_"+tool)/"candidate"
            if not (helper.parent/"original").exists():
                helper.rename(helper.parent/"original")
            else:
                assert helper.samefile(rebuilt)
                helper.unlink()
            try:
                candidate(prefix+"checkoutall/export.py",*flags)
            except subprocess.CalledProcessError as error:
                assert error.returncode==1
            else:
                raise AssertionError(f"checkout bypassed missing {tool}")
            assert not (repo/"out").exists()
            os.link(rebuilt,helper)
            assert helper.samefile(rebuilt)
            print(f"PASS {name} missing {tool} refused before output")
    assert candidate(prefix+"checkoutall/export.py",*flags)==b""
    assert manifest(repo)==manifest(oracle)==[(b"out/"+p,b) for p,b in baseline]
    assert (repo/"src/lib.rt").read_bytes()==b"broken"
    return (repo/".git/index").read_bytes()


flags = ["checkout-index","--prefix=out/","--all"]
packages = {"checkoutall":files,"branchinstall":[f for f in files if f not in
            ("proofs/Invariants.antt","export.py")]+["files.py"]}
packages["treeindexwrite"] = packages["branchinstall"]
packages["checkoutfile"] = files
packages["indexsnapshot"] = [f.replace("export.py","snapshot.py") for f in files]
packages["looseread"] = [f.replace("files.py","read.py") for f in packages["branchinstall"]]


def current_sources(directory):
    rows = []
    for file in directory.rglob("*"):
        assert not file.is_symlink()
        if file.is_dir():
            continue
        assert file.is_file()
        path = os.fsencode(file.relative_to(directory))
        if path not in (b"code",b"candidate"):
            rows.append((path,file.read_bytes()))
    return sorted(rows)


def roster(generation):
    paths = [(key.encode(), here.parent/(generation+"_"+key)) for key in packages]
    return ([(k,(d/"candidate").read_bytes()) for k,d in paths],
            [(k,verdicts[d]) for k,d in paths])


def preflight(key,accept=True,custom=None):
    root,reference,_,expected,index,payload,directory = states[key]
    # Use the first export and expected future rows until the second build.
    try:
        verify(payload,observe(root/".git",b"main"),index,exports[key],expected,
               manifest(reference),replays[key],expected,current_sources(directory),
               (directory/"candidate").read_bytes(),verdicts[directory],
               *(custom or (*roster("first"),key.encode())), approvals, pins)
    except subprocess.CalledProcessError as error:
        assert not accept and error.returncode==2
    else:
        assert accept


def challenge(directory, replacement, check):
    target = directory/"candidate"
    original = target.read_bytes()
    assert original==verdicts[directory] and replacement!=original
    check(True)
    try:
        for damaged in (original[:-1]+bytes([original[-1]^1]), original[:-1], replacement):
            target.write_bytes(damaged)
            check(False)
    finally:
        target.write_bytes(original)
    check(True)
    print(f"PASS {directory.name} rejected byte flip, truncation and substitution")


def validate(rows,accept,reference=None,source_copy=None,final_rows=None):
    # Prebuild challenges use expected rows until the second copy exists.
    if final_rows is None:
        final_rows = final_copies.get(name,baseline)
    try:
        verify(before,observe(repo/".git",b"main"),(repo/".git/index").read_bytes(),
               manifest(repo),rows,manifest(oracle) if reference is None else reference,
               replays[name] if source_copy is None else source_copy,final_rows,current_sources(replay),
               (active/"candidate").read_bytes(),verdicts[active],
               *roster("first" if active==replay else "second"),name.encode(), approvals, pins)
    except subprocess.CalledProcessError as exc:
        assert exc.returncode==2 and not accept
    else:
        assert accept

def challenge_binding(key,i):
    repo,oracle,_,baseline,index,payload,directory = states[key]
    prefix = (payload,observe(repo/".git",b"main"),index,exports[key],baseline,
              manifest(oracle),replays[key],baseline,current_sources(directory))
    tools,saved = roster("first")
    j = (i+1)%6
    def selection(k):
        return (*prefix,tools[k][1],saved[k][1],tools,saved,tools[k][0])
    def refuse(k,manifests,policy=pins):
        try:
            verify(*selection(k),manifests,policy)
        except subprocess.CalledProcessError as exc:
            assert exc.returncode==2
        else:
            raise AssertionError("accepted wrong package")
    previous(*selection(j))
    refuse(j,approvals)
    swapped = approvals.copy()
    swapped[i],swapped[j] = swapped[j],swapped[i]
    refuse(i,swapped)
    damaged = approvals.copy()
    path,body = damaged[i][-1]
    damaged[i] = damaged[i][:-1]+[(path,body+b"!")]
    refuse(i,damaged)
    approved(*selection(j),swapped)
    refuse(j,swapped)
    crossed = pins.copy()
    crossed[i],crossed[j] = crossed[j],crossed[i]
    refuse(i,approvals,crossed)
    altered = pins.copy()
    altered[i] = pins[i][:-1] + (b"0" if pins[i][-1:]!=b"0" else b"1")
    refuse(i,approvals,altered)
    pinned(*selection(j),swapped,crossed)
    refuse(j,swapped,crossed)
    print(f"PASS {key} M139 accepted a full policy swap, M140 refused")
    for k in range(6):
        if k==i:
            continue
        changed = pins.copy()
        changed[k] = pins[k][:-1] + (b"0" if pins[k][-1:]!=b"0" else b"1")
        pinned(*selection(i),approvals,changed)
        refuse(i,approvals,changed)
    print(f"PASS {key} refused edits to all five unselected pins")

    # A dishonest verdict source can still mislabel executable bytes.
    # Only submit the altered packet to the checker. Never run these bytes.
    forged = tools.copy()
    forged[i] = (tools[i][0],tools[j][1])
    assert forged[i]!=tools[i]
    verify(*prefix,forged[i][1],forged[i][1],forged,forged,tools[i][0],approvals,pins)
    print(f"PASS {key} matching mislabeled executable and verdict still accepted")


# Independent Git commit-tree fixtures in fixed role order.
pins = [
    b"72d77c6210cf1baea17e5a94959844128e1abc28",  # checkoutall
    b"3e5f30548ae2444eea69a133779db0926de85501",  # branchinstall
    b"30732b1c5cdd68ded62928e0db17b8556c33f250",  # treeindexwrite
    b"c4dc496bd3e8cb9bb2de20e6ac8f45ed4b4c630f",  # checkoutfile
    b"5f8f6306a0d4fc93b25007f1e7033bad802aa730",  # indexsnapshot
    b"423be2835ac32d79f551e836fe449fd6d6167452",  # looseread
]
approvals = [sorted((p.encode(),(here.parent/key/p).read_bytes()) for p in paths)
             for key,paths in packages.items()]
verdicts = {}
exports = {}
replays = {}
final_copies = {}
states = {}
with tempfile.TemporaryDirectory() as tmp:
    for name,paths in packages.items():
        sources = {f:(here.parent/name/f).read_bytes() for f in paths}
        repo,oracle = Path(tmp)/name,Path(tmp)/(name+"_git")
        subprocess.run([sys.executable,here.parent/"initrepo/init.py","init","-b","main",repo.name],
                       cwd=tmp,check=True,env=isolated)
        git(tmp,"init","-q","--template=","-b","main","--object-format=sha1",oracle.name)
        git(oracle,"config","core.logAllRefUpdates","false")
        stage(sources)
        check(b"","root",sources)
        git(repo,"fsck","--strict","--no-dangling")
        pin = git(oracle,"rev-parse","HEAD").strip()
        assert pin == pins[list(packages).index(name)]
        print("PIN",name,pin.decode())
        for root in (repo,oracle):
            (root/"src/lib.rt").write_bytes(b"broken")
        (oracle/".git/index").unlink()
        git(oracle,"read-tree","HEAD")
        git(oracle,*flags)
        baseline = sorted((p.encode(),b) for p,b in sources.items())
        first = recover("")
        exports[name] = manifest(repo)
        with tempfile.TemporaryDirectory(prefix="gen_",dir="/rt/rattle") as fresh:
            package = Path(fresh)
            shutil.copytree(repo/"out",package,dirs_exist_ok=True)
            args = (repo/".git",b"main",pin,0,pin,baseline,package)
            before = capture(*args)
            replay = compile_copy(package,"first")
            assert before==capture(*args)
            states[name] = repo,oracle,pin,baseline,first,before,replay
            print(f"PASS first {name} recovered {len(paths)} files and matched verdict")

    for key,paths in packages.items():
        adapter = next(p for p in paths if p.endswith(".py") and p!="test.py")
        target = states[key][-1]/adapter
        body = target.read_bytes()
        preflight(key)
        try:
            target.write_bytes(body+b"# unexpected edit")
            preflight(key,False)
            target.write_bytes((states["checkoutall"][-1]/"test.py").read_bytes())
            preflight(key,False)
        finally:
            target.write_bytes(body)
        preflight(key)
        print(f"PASS {key} edited and swapped adapters refused before use")

    for key in states:
        other = next(k for k in states if k!=key)
        challenge(states[key][-1],verdicts[states[other][-1]],lambda ok: preflight(key,ok))

    tools,saved = roster("first")
    for i,key in enumerate(states):
        challenge_binding(key,i)
        other = (i+1)%len(tools)
        crossed = saved.copy()
        crossed[i],crossed[other] = crossed[other],crossed[i]
        preflight(key,False,(tools,saved,tools[other][0]))
        preflight(key,False,(tools,crossed,key.encode()))
        preflight(key,False,(tools[:i]+tools[i+1:],saved[:i]+saved[i+1:],key.encode()))
        print(f"PASS {key} wrong role, crossed verdicts and shared omission refused")

    reader = here.parent/"looseread/read.py"
    reader.rename(reader.with_name("original.py"))
    os.link(states["looseread"][-1]/"read.py",reader)
    assert reader.samefile(states["looseread"][-1]/"read.py")
    for name,(repo,oracle,pin,baseline,first,before,replay) in states.items():
        (repo/"out").rename(repo/"first-export")
        for key in states:
            preflight(key)
        second = recover("first_")
        assert first==second
        print(f"PASS six tools recovered {name} with identical {len(second)} byte index and Git export")
        with tempfile.TemporaryDirectory(prefix="gen_",dir="/rt/rattle") as fresh:
            package = Path(fresh)
            shutil.copytree(repo/"out",package,dirs_exist_ok=True)

            active = replay

            validate(inputs(package),True)
            reference = manifest(oracle)
            validate(inputs(package),False,reference[:-1])
            validate(inputs(package),False,reference[::-1])
            path, data = reference[-1]
            validate(inputs(package),False,reference[:-1]+[(path,data+b"!")])
            print(f"PASS {name} refused incomplete, reversed and altered Git exports")
            other = next(k for k in states if k!=name)
            validate(states[other][3],False)
            validate(inputs(package),False,source_copy=replays[other])
            validate(inputs(package),False,source_copy=replays[name][1:])
            p, b = replays[name][-1]
            validate(inputs(package),False,source_copy=replays[name][:-1]+[(p,b+b"!")])
            print(f"PASS {name} rejected swapped, incomplete and edited replay sources")
            file = package/"src/lib.rt"
            body = file.read_bytes()
            file.write_bytes(body+b"!")
            validate(inputs(package),False)
            file.write_bytes(body)
            validate(inputs(package),True)
            print(f"PASS {name} rejected crossed package and changed source")
            final = compile_copy(package,"second")
            assert inputs(package)==baseline

    # All six second-generation verdicts must exist before running a suite.
    for name,(repo,oracle,pin,baseline,first,before,replay) in states.items():
        other = next(k for k in states if k!=name)
        final = here.parent/("second_"+name)
        rows = final_copies[name]
        active = final
        validate(rows,True)
        captured = final_copies[name]
        validate(rows,False,final_rows=replays[other])
        validate(rows,False,final_rows=captured[:-1])
        p, b = captured[0]
        validate(rows,False,final_rows=[(p,b+b"!")]+captured[1:])
        validate(rows,True,final_rows=captured)
        print(f"PASS {name} rejected swapped, incomplete and edited second copies")
        for part in ("code","candidate"):
            equal = (replay/part).read_bytes()==(final/part).read_bytes()
            print(f"COMPARE {name} {part} identical={equal}")
        # Prefer a same-tool substitution when the two builds differ.
        substitute = verdicts[replay]
        if substitute==verdicts[final]:
            substitute = verdicts[states[other][-1]]
        challenge(final,substitute,lambda ok: validate(rows,ok))
        for key in states:
            preflight(key)
        validate(rows,True)
        subprocess.run([sys.executable,"-u","test.py"],cwd=final,check=True)
        print(f"PASS second {name} matched verdict and ran recovered suite")
