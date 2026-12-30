#!/bin/bash
# Inside a disposable amd64 container holding the pinned tree under /rt.
set -euo pipefail
cd /rt/rattle
if ! test -x /tmp/bazel; then
    test "$(cat .bazelversion)" = 9.3.1
    curl -fsSL --retry 3 https://releases.bazel.build/9.3.1/release/bazel-9.3.1-linux-x86_64 -o /tmp/bazel
    echo '7f775b54bbec487efaf0f49ccda1d2ed02cd34f582edfdd6aeeec76e39ef585c  /tmp/bazel' | sha256sum -c -
    chmod +x /tmp/bazel
fi
if [[ "$#" == 0 ]]; then set -- //blob:candidate; fi
/tmp/bazel --host_jvm_args=-XX:ActiveProcessorCount=2 build --jobs=2 --spawn_strategy=processwrapper-sandbox \
    --define checked=off "$@"
