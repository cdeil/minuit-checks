#!/usr/bin/env bash
# Test the MINOS change on the pinned iminuit engine and on its alternative transformation.
set -euo pipefail
out=${1:-}
if [[ -n $out ]]; then
    mkdir -p "$out"
    out=$(cd "$out" && pwd)
fi
here=$(cd "$(dirname "$0")" && pwd)
tasks="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
mkdir -p "$tasks"
work=$(mktemp -d "$tasks/minos.XXXXXXXX")
trap 'rm -r "$work"' EXIT
cd "$work"
rev=e030ff15a06f50a7f15a3da3422aaa91869c427e
core=035820a70b41c3e29dafa1ea564b884b56ef0599
pr=69784e8243adead44187addc5d2a9c233203d022
mkdir src
curl -fsSL "https://codeload.github.com/scikit-hep/iminuit/tar.gz/$rev" |
    tar xzf - -C src --strip-components=1
mkdir -p src/extern/Minuit2
curl -fsSL "https://codeload.github.com/GooFit/Minuit2/tar.gz/$core" |
    tar xzf - -C src/extern/Minuit2 --strip-components=1
uv venv --python 3.14 env
source env/bin/activate
uv pip install numpy==2.5.5 scipy==1.18.1 gammapy==2.2
export CMAKE_BUILD_PARALLEL_LEVEL=${JOBS:-6}
export MPLCONFIGDIR="$work/mpl"
run() {
    uv build --python "$VIRTUAL_ENV/bin/python" --wheel --out-dir "$work/$1" src >&2
    python -m zipfile -e "$1"/*.whl "$1"
    PYTHONPATH="$work/$1" python "$here/../../../checks/scaling/onoff.py" > "$1.rows"
    PYTHONPATH="$work/$1" python "$here/units.py" > "$1.units"
}
apply_patch() {
    local patch=$1
    shift
    (cd src && git apply "$@" -p3 --include='extern/Minuit2/src/*' --directory=extern/Minuit2 "$here/$patch.patch")
}
run base
apply_patch exact-limit
grep -q 'outward scan' src/extern/Minuit2/src/MnMinos.cxx
run minos
apply_patch direction
grep -q 'distance / maxRange' src/extern/Minuit2/src/MnFunctionCross.cxx
run cross
apply_patch direction -R
curl -fsSL "https://raw.githubusercontent.com/root-project/root/$pr/math/minuit2/src/MnParameterTransformation.cxx" > src/extern/Minuit2/src/MnParameterTransformation.cxx
run both
apply_patch exact-limit -R
run conversion
echo 'engine scale n minimum interval gained lost minos_calls'
for pair in 'base base' 'base minos' 'minos cross' 'conversion conversion' 'conversion both'; do
    read -r base variant <<< "$pair"
    awk -v label="$variant" '
    FNR==1 { next }
    {
       key = ""
       for (i=1; i<=9; i++) key = key " " $i
       if (NF!=20) exit 2
    }
    NR==FNR { keys[FNR] = key; fit[FNR] = $14; pass[FNR] = $19; next }
    {
       if (key != keys[FNR] || $14 != fit[FNR]) exit 2
       n[$6]++
       ok[$6] += $14
       interval[$6] += $19
       gain[$6] += $19 && !pass[FNR]
       lost[$6] += !$19 && pass[FNR]
       calls[$6] += $20
    }
    END {
       split("raw power step", modes)
       for (i=1; i<=3; i++){
           m=modes[i]
           if (n[m]!=810) exit 2
           print label, m, n[m], ok[m], interval[m], gain[m], lost[m], calls[m]
       }
    }' "$base.rows" "$variant.rows"
done
echo 'unit n before after gained lost valid_but_wrong_before valid_but_wrong_after'
awk '
    FNR==1 { next }
    NR==FNR { key[FNR]=$0; p[FNR]=$12; v[FNR]=$11; next }
    {
       split(key[FNR], fields)
       for (i=1; i<=7; i++) if ($i != fields[i]) exit 2
       if (!n[$1]++) units[++m]=$1
       before[$1]+=p[FNR]
       after[$1]+=$12
       gained[$1]+=!p[FNR] && $12
       lost[$1]+=p[FNR] && !$12
       wrong[$1]+=v[FNR] && !p[FNR]
       miss[$1]+=$11 && !$12
    }
    END {
       if (m!=6) exit 2
       for (i=1; i<=m; i++) {
          u=units[i]
          if (n[u]!=216) exit 2
          print u, n[u], before[u], after[u], gained[u], lost[u], wrong[u], miss[u]
       }
    }' minos.units cross.units
if [[ -n $out ]]; then cp ./*.rows ./*.units "$out/"; fi
