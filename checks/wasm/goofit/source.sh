#!/usr/bin/env bash
# Compare every inc/ and src/ file in the standalone packages with CERN ROOT.
set -euo pipefail
tasks="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
mkdir -p "$tasks"
work=$(mktemp -d "$tasks/root-source.XXXXXXXX")
trap 'rm -r "$work"' EXIT
cd "$work"
git init -q --bare root.git

compare() {
    local tag=$1 root=$2 package=$3 digest=$4
    git -C root.git fetch -q --filter=blob:none --depth=1 https://github.com/root-project/root.git \
        "refs/tags/$tag:refs/tags/$tag"
    test "$(git -C root.git rev-parse "$tag^{commit}")" = "$root"
    git -C root.git ls-tree -r "$root" -- math/minuit2 math/mathcore core/foundation > root-files
    curl -fsSL --retry 3 "https://codeload.github.com/GooFit/Minuit2/tar.gz/$package" -o pkg.tar.gz
    echo "$digest  pkg.tar.gz" | shasum -a 256 -c -
    mkdir "$tag"
    tar xf pkg.tar.gz -C "$tag" --strip-components=1
    (
        cd "$tag"
        find inc src -type f | LC_ALL=C sort > ../paths
        git hash-object --no-filters --stdin-paths < ../paths > ../hashes
    )
    # The standalone build includes a few dependencies from outside math/minuit2.
    paste hashes paths | awk -v tag="$tag" '
        NR == FNR { blobs[$4] = $3; next }
        {
            path = "math/minuit2/" $2
            if ($2 ~ /^inc\/(Math|Fit)\//) path = "math/mathcore/" $2
            if ($2 ~ /^inc\/ROOT\//) path = "core/foundation/" $2
            if ($2 ~ /^src\/math\/.*[.]cxx$/) path = "math/mathcore/src/" substr($2, 10)
            count++
            if (blobs[path] != $1) { print "Mismatch:", $2, path; bad++ }
        }
        END {
            printf "%s: %d of %d files match ROOT\n", tag, count - bad, count
            if (count != 169 || bad) exit 1
        }' root-files -
}
compare v6-40-02 d4c0003542952bec9c4edc86c419784a32875e9d c0c6a26a6510f52b887af7965762b31302930e2c \
    633fa5b3c2fa36d75165e519934bd96e79a4ba55462ace5958bf6113a8562322
compare v6-42-00 ee60383227ba1b4eae87494b483c1c274c06b204 035820a70b41c3e29dafa1ea564b884b56ef0599 \
    fe1ca937729b7cb02508ea0850f85999b5e33188bc49772e5f9232bbfc125c97
