#!/usr/bin/env bash
# Materialize each complete standalone diff, including the independent overlays.
# Run in a fresh directory made by validation-1231/prepare.sh.
set -euo pipefail
[[ -f .minuit2-validation && -d base/math/minuit2 && -d patches ]] || exit 2
q=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d "$PWD/compose-XXXXXX")
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/math"
cp -R base/math/minuit2 "$tmp/math/"
git -C "$tmp" init -q
git -C "$tmp" add -f math/minuit2
diffset() {
    local name=$1
    shift
    if [[ -e patches/$name.patch ]]; then echo "Already exists: patches/$name.patch" >&2; exit 2; fi
    git -C "$tmp" restore --worktree math/minuit2
    for patch in "$@"; do
        git -C "$tmp" apply --whitespace=error - < "$patch"
    done
    git -C "$tmp" diff --check
    git -C "$tmp" -c diff.suppressBlankEmpty=true diff --no-ext-diff > "patches/$name.patch"
    test -s "patches/$name.patch"
}
diffset early "$q/experiments/early.patch"
diffset guarded "$q/experiments/guarded.patch"
diffset axis-only "$q/experiments/guarded.patch" "$q/experiments/axis-only.patch"
diffset two-starts "$q/experiments/guarded.patch" "$q/experiments/two-starts.patch"
diffset failed-point "$q/alternative/failed-point-retry.patch" "$q/alternative/bracket-crossing.patch"
