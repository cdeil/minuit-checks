#!/usr/bin/env bash
# Run once, from a scratch directory with the desired patches already in place.
set -euo pipefail
root=${1:?Usage: prepare-full.sh ROOT_SOURCE}
ref=5a24534344ecfc010308504c07caa97495aa58d6
[[ -f .minuit2-validation && -d base/math/minuit2 && ! -e src && ! -e build && ! -e base.xml ]] || {
    echo 'Use a fresh prepare.sh directory with no full build' >&2
    exit 2
}
git -C "$root" cat-file -e "$ref^{commit}"
mkdir src
git -C "$root" archive "$ref" | tar -xf - -C src
# Keep a small, unmodified copy of the exact union of changed files.
python3 - <<'PY'
from pathlib import Path
import shutil
import subprocess as sp

pristine=Path("full-reference")
pristine.mkdir()
for folder in ("patches","full-patches"):
    for patch in sorted(Path(folder).glob("*.patch")):
        result=sp.check_output(["git","apply","--numstat","-z","-"],input=patch.read_bytes())
        for record in result.split(b"\x00"):
            if not record:
                continue
            name=Path(record.split(b"\t",2)[2].decode())
            if name.is_absolute() or ".." in name.parts:
                raise ValueError(name)
            src=Path("src")/name
            dest=pristine/name
            if not src.is_symlink() and not src.exists() and src.parent.is_dir():
                continue  # New file. full.py tracks it when the patch is applied.
            if src.is_symlink() or not src.is_file():
                raise ValueError(f"{patch}: expected a modified regular file {name}")
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(src,dest)
if not any(pristine.rglob("*.cxx")):
    raise ValueError("Provide the patch set before preparing the full build")
PY
flags=()
if [[ "$(uname)" == Darwin ]]; then
    flags+=(-Dbuiltin_xxhash=ON)
fi
cmake -S src -B build -G Ninja -DCMAKE_BUILD_TYPE=RelWithDebInfo -Dminimal=ON \
   -Droofit=ON -Dtesting=ON -Dbuiltin_gtest=ON -Dbuiltin_nlohmannjson=ON "${flags[@]}" > configure.log 2>&1
touch .minuit2-full
python3 "$(dirname "$0")/full.py" --jobs "${JOBS:-6}" --baseline
