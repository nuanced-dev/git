set -euo pipefail
cd "$(dirname "$0")"
mkdir -p evidence
bash setup.sh > evidence/setup.log 2>&1
bash reference.sh > evidence/upstream.log 2>&1
bash check.sh > evidence/checked.log 2>&1
bash run.sh --full > evidence/comparison.log 2>&1
bash mutate.sh > evidence/mutation.log 2>&1
bash run.sh --full > evidence/restored.log 2>&1
cmp evidence/{comparison,restored}.log
bash demo.sh blob
