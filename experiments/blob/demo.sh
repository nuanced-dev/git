# Short offline replay of the recorded Linux run.
set -euo pipefail
cd "$(dirname "$0")/evidence"
echo "Git oracle and upstream stdin check"
grep -E '^git version|hash from stdin$|^# passed' upstream.log
grep -c '# skip' upstream.log | sed 's/$/ expensive tests skipped/'
echo "Proof build and executable identity"
grep -E 'Build completed successfully|blob.theorem|candidate.verdict|/tmp/b1/candidate$' checked.log
echo "Byte count, serialized header and SHA-1"
awk '/^(0 |3 |9 |10 |100 |1000 |9999 |PASS)/ && !seen[$1]++' comparison.log
echo "Change the units digit to the tens digit for two-digit lengths"
grep -m1 '^error:' rejected.log
grep -E '^FAIL|^expected=|^Detected' mutation.log
echo "Restored proof and repeated comparison"
cmp comparison.log restored.log
grep '^PASS' restored.log
if [[ ${1:-} == blob ]]; then exit 0; fi
echo "Blob decode, ordered tree bodies and commit bodies"
cat decode-tests.log tree-body-tests.log commit-tests.log
echo "Byte-level contracts only. Hash libraries and IO are trusted."
