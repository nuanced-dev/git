set -euo pipefail
docker cp compare.py vgblob:/tmp/b1/
docker exec -w /tmp/b1 vgblob python3 compare.py "$@"
