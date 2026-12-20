#!/usr/bin/env bash
# Verify candidate diffs against source archives. Never check out a branch.
set -euo pipefail

src=${1:-$HOME/code/oss}
here=$(cd "$(dirname "$0")" && pwd)
tasks="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
mkdir -p "$tasks"
work=$(mktemp -d "$tasks/patch-check.XXXXXXXX")
trap 'rm -r "$work"' EXIT

extract() {
    local target=$work/$1 repo=$src/$2 revision=$3
    shift 3
    git init -q "$target"
    git -C "$repo" archive "$revision" "$@" | tar xf - -C "$target"
}

extract root root 13fa4754e611b6dafe036acd253b5e841ea5b4d2 math/minuit2 \
    roofit/roofitcore/test/TestStatistics/testLikelihoodGradientJob.cxx
extract draft root 69784e8243adead44187addc5d2a9c233203d022 math/minuit2
extract python iminuit e030ff15a06f50a7f15a3da3422aaa91869c427e doc/faq.rst src tests
extract gammapy gammapy 638746ca98d685b35f4e2c56152ff719ab315370 gammapy/modeling
extract rust minuit2-rs bf6f3680fa36c62ff5e6a6198c731d9e69324828 \
    src tests CONTRIBUTING.md scripts verification/workloads
extract astronomy minuit2-rs 815880c43a2d68537b2bad3bd9d9b34cdf08c455 web
extract minos minuit2-rs fc394c618d2e201dad4547264b4224572d74e340 src/minos tests/bounded_minos.rs

cd "$here"
count=0
while IFS= read -r patch; do
    case "$patch" in
        ./iminuit/*|./root/hesse/iminuit-status.patch) base=python ;;
        ./gammapy/*) base=gammapy ;;
        ./minuit2-rs/astronomy/*) base=astronomy ;;
        ./minuit2-rs/minos/bracket.patch) base=minos ;;
        ./minuit2-rs/*) base=rust ;;
        ./root/hesse/*|./root/two-sided/*) base=draft ;;
        ./root/minos/direction.patch) continue ;;
        ./root/*) base=root ;;
        *) echo "No source specified for $patch" >&2; exit 1 ;;
    esac
    echo "$base  $patch"
    git -C "$work/$base" apply --check --whitespace=error-all "$here/$patch"
    count=$((count + 1))
done < <(find . -type f -name '*.patch' | sort)

# The second MINOS test uses headers introduced by the first.
git -C "$work/root" apply --whitespace=error-all "$here/root/minos/exact-limit.patch"
git -C "$work/root" apply --check --whitespace=error-all "$here/root/minos/direction.patch"
echo "Verified $((count + 1)) patches against their recorded revisions."
