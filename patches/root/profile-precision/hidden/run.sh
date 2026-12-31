#!/usr/bin/env bash
# Run against Release standalone archives built from the same ROOT revision.
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
build=$(cd "${1:?Usage: run.sh STANDALONE_BUILD NEW_OUTPUT_DIRECTORY}" && pwd)
mkdir "${2:?Usage: run.sh STANDALONE_BUILD NEW_OUTPUT_DIRECTORY}"
out=$(cd "$2" && pwd)
cd "$build"
for variant in base profile-quartic; do
    bash "$here/../../validation-1231/probe.sh" "$variant" "$here/hidden-well.cxx" "$out/$variant"
    "$out/$variant" "$variant" | tee "$out/$variant.log"
done
diff -u <(sed -n '/^double /p' "$out/base.log") <(sed -n '/^double /p' "$out/profile-quartic.log")
