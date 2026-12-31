# Optional extra checks for BANDS=1 in checks/maps/native.sh.
# Uses that driver's scratch directory, compiler, runner and output directory.
measure_band() {
    local variant=$1 seed
    compile "$study/distances.cpp"
    "${runner[@]}" > "$out/$variant-distances.txt"
    if [[ $variant == *-double || ${WASM:-0} == 1 ]]; then return; fi
    compile "$study/../hesse/fitgrid.cpp"
    ./probe > "$out/$variant-wide.txt"
    compile "$study/../boundary/sweep.cpp"
    for seed in 24709 24710 24715 24716; do
        ./probe "$seed" > "$out/$variant-$seed.txt"
    done
}

report_bands() (
    cd "$out"
    for type in native double; do
        echo "Maps · $type"
        awk -v expected=1344 -f "$study/band.awk" {base,draft,narrow,percent}-$type.txt
        echo "Worst relative errors by decade · $type · value and derivative"
        paste {base,draft,narrow,percent}-$type-distances.txt
    done
    if [[ ${WASM:-0} == 1 ]]; then exit; fi
    echo "Wide intervals"
    awk -v expected=1920 -f "$study/band.awk" {base,draft,narrow,percent}-native-wide.txt
    echo "Random fits · pass gained lost accepted_miss infeasible count_mismatches calls"
    for seed in 24709 24710 24715 24716; do
        awk -f "$study/../boundary/score.awk" {base,draft,narrow,percent}-native-$seed.txt
    done
)
