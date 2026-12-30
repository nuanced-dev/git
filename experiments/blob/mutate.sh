# Run only after check.sh. Limit the edit to the Linux copy.
set -euo pipefail
docker exec -w /rt/rattle/blob vgblob bash -ec '
sed -i "s/32,t,u,0/32,t,t,0/" src/lib.rt
grep -F "32,t,t,0" src/lib.rt'
if docker exec vgblob bash /tmp/build.sh > evidence/rejected.log 2>&1; then
    echo "unexpected proof success"
    exit 1
fi
grep -Fq 'goal returns-then-n-lt100' evidence/rejected.log
grep -E '^error:|^    goal ' evidence/rejected.log
docker exec -w /rt/rattle/blob vgblob sed -i '/o3 = True,/a\    proved = False,' BUILD.bazel
docker exec vgblob bash /tmp/build.sh
docker exec vgblob cp /rt/rattle/bazel-bin/blob/candidate /tmp/b1/mutant
bash run.sh --mutant
bash check.sh
