#!/usr/bin/env bash
# Run FitBenchmarking on one problem set with one variant of the Minuit controller.
# usage: run.sh <set> <variant>     needs: T (work folder), PY (Python), FB (clone at 67bbc42)
set -euo pipefail
set_=$1 variant=$2
name=${set_%+exact} exact=${set_#"${set_%+exact}"}  # "<set>+exact": see below
: "${T:?}" "${PY:?}" "${FB:?}"
here=$(cd "$(dirname "$0")" && pwd)
P=$FB/examples/benchmark_problems
cost=weighted_nlls
case $name in
  NIST) dirs="$P/NIST/low_difficulty $P/NIST/average_difficulty $P/NIST/high_difficulty" ;;
  SAS_modelling)  # without broad_peak: sasmodels 1.0.12 renamed its parameters, and that ends the whole run
    dirs="$P/SAS_modelling/SASView_Simple_Shapes_1D $P/SAS_modelling/SASView_Moderate_Shapes_1D $T/SAS_Independent"
    if [ ! -d $T/SAS_Independent ]; then
      tmp=$(mktemp -d "$T/tmp.XXXX"); cp -R $P/SAS_modelling/SASView_Shape_Independent_1D "$tmp/s"; rm "$tmp"/s/*broad_peak*.txt; mv "$tmp/s" $T/SAS_Independent
    fi ;;
  SAS_part*) dirs=$T/$name ;;  # the same problems in parts, to run them in parallel
  SAS_complex) dirs=$P/SAS_modelling/SASView_Complex_Shapes_1D ;;
  synthetic_data) dirs="$P/synthetic_data/backtobackexp $P/synthetic_data/gaussian" ;;
  Mantid_System_Test_Data) dirs=$P/Mantid_System_Test_Data/osi97935 ;;
  Poisson-cost) dirs=$P/Poisson; cost=poisson ;;
  NIST-unweighted) dirs="$P/NIST/low_difficulty $P/NIST/average_difficulty $P/NIST/high_difficulty"; cost=nlls ;;
  *) dirs=$P/$name ;;
esac
runs=1 limit=60
case $variant in
  shipped) ini=main; case $name in NIST|simple_tests) ini=all ;; esac ;;
  tol|abs-tol|steps-abs) ini=simplex ;;
  leastsq*|combo|fixed*) ini=leastsq ;;
  runs5) ini=minuit runs=5; [ $name != NIST ] || ini=main ;;
  *) ini=minuit ;;
esac
jac=best_available
# "+exact": Mantid gets all digits of the parameters, and no solver gets its
# Jacobian, which is wrong for peaks. Derivatives are differences for all.
[ -z "$exact" ] || jac=scipy
src=$T/src-$variant$exact out=$T/out/$set_-$variant
if [ ! -d "$src" ]; then
  tmp=$(mktemp -d "$T/tmp.XXXX")
  cp -R "$FB/fitbenchmarking" "$tmp/fitbenchmarking"
  patch -s -d "$tmp" -p1 < "$here/patches/count-calls.patch"
  p=$variant
  case $variant in fixed*) p=leastsq-tol ;; esac
  [ -f "$here/patches/$p.patch" ] && patch -s -d "$tmp" -p1 < "$here/patches/$p.patch"
  [ -z "$exact" ] || patch -s -d "$tmp" -p1 < "$here/patches/mantid-precision.patch"
  mv "$tmp" "$src"
fi
rm -rf "$out"; mkdir -p "$out" "$T/records"
sed "s#@OUT@#$out/results#; s#@COST@#$cost#; s#^num_runs: 1#jac_method: $jac\nnum_runs: $runs#; s#^max_runtime: 60#max_runtime: $limit#" "$here/$ini.ini" > "$out/options.ini"
export FITBM_RECORD=$T/records/$set_-$variant.jsonl PYTHONPATH=$src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
# "fixed": iminuit with our patches R32, R56, R57 and R81 for Minuit2, "fixed-trs": also R40, and FUMILI with "trs"
case $variant in fixed) PYTHONPATH=$src:$T/lib-fixed ;; fixed-trs) PYTHONPATH=$src:$T/lib-trs ;; esac
rm -f "$FITBM_RECORD"
cd "$out"
"$PY" -m fitbenchmarking.cli.main -o options.ini -p $dirs > log.txt 2>&1
echo "$set_ $variant: $(wc -l < "$FITBM_RECORD") fits"
