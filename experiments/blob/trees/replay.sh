#!/usr/bin/env bash
# Run against the local Docker environment prepared by setup.sh and reference.sh.
set -euo pipefail
cd "$(dirname "$0")/.."
box=${BOX:-vgblob}
case ${1:-trees} in
	trees|negative|codec|codec-negative|substitutions) packages=(blob trees) ;;
	all) packages=(blob decode trees commits) ;;
	*) echo "usage: bash trees/replay.sh [trees|negative|codec|codec-negative|substitutions|all]" >&2; exit 2 ;;
esac

# The same compiler and Git sources as the four original checks.
git -C ../.. show dec13ab65fd1479d0d70a320aeac692fd289dcf2:tree.c |
	docker exec -i "$box" cmp - /git/tree.c
docker exec "$box" bash -ec '
	echo "4e5d430bc3da0ac290af65d97899923e08cb2941e95258d198666c8b752446f0  /tmp/src.tgz" | sha256sum -c -
	/git/git version
	sha256sum /git/git /git/tree.c
	echo "f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0  /rt/rattle/build/rattle" | sha256sum -c -
	echo "7f775b54bbec487efaf0f49ccda1d2ed02cd34f582edfdd6aeeec76e39ef585c  /tmp/bazel" | sha256sum -c -
'
for pkg in "${packages[@]}"; do
	(
		testfile=compare.py
		if [[ $pkg != blob ]]; then cd "$pkg"; testfile=test.py; fi
		set -- -cf - BUILD.bazel main.rs proofs specs src "$testfile"
		if [[ $pkg == trees ]]; then set -- "$@" read.rs codec.py substitutions.py; fi
		if [[ $(uname) == Darwin ]]; then set -- --no-xattrs "$@"; fi
		COPYFILE_DISABLE=1 tar "$@"
	) | docker exec -i "$box" bash -ec "mkdir -p /rt/rattle/$pkg; tar xf - -C /rt/rattle/$pkg"
done
if [[ ${1:-} == negative || ${1:-} == codec-negative ]]; then
	# Mutate only the disposable Linux copy and restore it even on failure.
	docker exec -w /rt/rattle "$box" bash -ec '
		scratch=$(mktemp -d)
		cp trees/src/lib.rt "$scratch/original"
		trap "cp $scratch/original trees/src/lib.rt" EXIT
		if [[ $1 == codec-negative ]]; then
			echo "Mutation: reject even a canonical body"
			sed -i "s/(same(out, body), count)/(false, count)/" trees/src/lib.rt
			target=reader
		else
			# Keep the equality branch but overlook collisions across modes.
			sed -i "s/ || \*n == \*m/ || *d == *e \&\& *n == *m/" trees/src/lib.rt
			target=candidate
		fi
		if cmp -s "$scratch/original" trees/src/lib.rt; then exit 1; fi
		if bash /tmp/build.sh "//trees:$target" > "$scratch/rejection" 2>&1; then
			echo "Unexpected proof success"; exit 1
		fi
		cat "$scratch/rejection"
		if [[ $target == reader ]]; then
			grep -Fq "Checking the theorem of //trees:trees failed" "$scratch/rejection"
			grep -Fq "specs.unpack" "$scratch/rejection"
			grep -Fq "goal returns" "$scratch/rejection"
		else
			grep -Fq "same_bytes" "$scratch/rejection"
			grep -Fq "found no proof" "$scratch/rejection"
		fi
	' bash "$1"
	exit 0
fi
if [[ ${1:-} == codec || ${1:-} == substitutions ]]; then
	echo "Checking //trees:reader and //trees:candidate"
	docker exec -w /rt/rattle "$box" bash -ec '
		bash /tmp/build.sh //trees:reader //trees:candidate
		sha256sum trees/{BUILD.bazel,main.rs,read.rs,src/lib.rt,specs/*.antt,proofs/*.antt,codec.py} \
			bazel-bin/trees/{trees.theorem,reader,reader.verdict,candidate,candidate.verdict}
		run=$(mktemp -d)
		cp "trees/$1.py" "$run/"
		for p in reader candidate; do
			cp bazel-bin/trees/$p "$run/"
			cmp "$run/$p" "bazel-bin/trees/$p.verdict"
			echo "PASS $p test copy matches verdict byte for byte"
		done
		cd "$run"
		if [[ $1 == codec ]]; then
			echo "Comparing both directions with compiled Git"
		else
			sha256sum substitutions.py
		fi
		python3 "$1.py"
	' bash "$1"
	exit 0
fi
for pkg in "${packages[@]}"; do
	if [[ $pkg == blob && ${1:-} != all ]]; then continue; fi
	echo "Checking //$pkg:candidate"
	docker exec -w /rt/rattle "$box" bash -ec '
		p=$1
		bash /tmp/build.sh "//$p:candidate"
		cmp bazel-bin/$p/candidate{,.verdict}
		sha256sum $p/{BUILD.bazel,main.rs,src/lib.rt,specs/*.antt,proofs/*.antt,*.py} \
			bazel-bin/$p/{candidate,candidate.verdict,$p.theorem}
		run=$(mktemp -d)
		cp bazel-bin/$p/candidate $p/*.py "$run/"
		cmp "$run/candidate" "bazel-bin/$p/candidate.verdict"
		echo "PASS $p executable matches verdict byte for byte"
		cd "$run"
		echo "Comparing $p with compiled Git"
		if [[ $p == blob ]]; then python3 compare.py --full; else python3 test.py; fi
	' bash "$pkg"
done
