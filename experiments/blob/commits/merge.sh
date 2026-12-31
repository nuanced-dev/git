#!/usr/bin/env bash
# Independent check using Git's own parent list and the writer's binary protocol.
set -euo pipefail
bin=$PWD
git=/git/git
repo=$(mktemp -d)
cd "$repo"
export GIT_AUTHOR_NAME=Test GIT_AUTHOR_EMAIL=test@example.org
export GIT_COMMITTER_NAME=Test GIT_COMMITTER_EMAIL=test@example.org
export GIT_AUTHOR_DATE='1117148400 +0000' GIT_COMMITTER_DATE='1117150200 +0000'
"$git" init --quiet --object-format=sha1
tree=$("$git" write-tree)
left=$(echo left | "$git" commit-tree "$tree")
right=$(echo right | "$git" commit-tree "$tree")
for pair in "$left $right" "$right $left"; do
    read -r first second <<<"$pair"
    id=$(printf 'merge\n\nparent literal' | "$git" commit-tree "$tree" -p "$first" -p "$second")
    "$git" cat-file commit "$id" >body
    "$bin/reader" <body >fields
    test "$(od -An -tu1 -j40 -N1 fields | tr -d ' ')" = 2
    got="$(cut -b42-81 fields | head -1) $(cut -b82-121 fields | head -1)"
    test "$got" = "$("$git" show -s --format=%P "$id")"
    test "$got" = "$pair"
    "$bin/candidate" <fields >copy
    cmp body copy
    echo "Git merge  ${id:0:12}"
    echo "Recovered  ${first:0:12} then ${second:0:12}"
    echo "PASS exact body including unterminated message"
done
