# What made the restart search work?

On a four-parameter coupled Rastrigin objective, the adaptive Julia search reached the known minimum in all eight initial runs with numerical gradients. Moving the origin by 10 reduced that to zero. A second sample of 64 seeds gave 64 passes at the original origin and zero after the shift. All 128 fits reported success. The same effect appears with analytical gradients.

**Check whether zero has physical meaning before using the absolute parameter value as a restart scale.** With finite bounds one can centre the coordinates on the box, or choose scales independently of the origin. A shifted problem is a useful control for either proposal. Always count discarded starts.

## Same input vectors

[paired.py](paired.py) makes 25 starts per problem and seed, the supplied point and 24 stratified points inside the box. It uses exactly the same numbers with and without gradients. The Python and [Julia](paired.jl) runners each evaluate 1,600 separate fits, including a HESSE after MIGRAD. Both request a 1,200-call local MIGRAD limit. These runs have no shared hard cap. Each solver can exceed its local limit during a step. Counts are taken at the callbacks. All fixed coordinates and limits are checked. The selected minimum is the lowest valid finite result. The Python checker recalculates the objectives from the returned points.

The comparisons use iminuit 2.34.0 (stable), iminuit `27c13b6c` built with ROOT `5a24534344` (master), and [NativeMinuit.jl 0.8.1](https://github.com/fkguo/NativeMinuit.jl/tree/af707a511454d7b9b5161fc8c7aa7c207cdbd9aa) on macOS arm64. The main [fit collection](README.md) runs its own policies and budget.

“Julia shared” uses the same fixed list of starts as Python. “Julia adaptive” rescores the [native restart experiment](../ports/native-minuit.md#going-beyond-a-local-minimum) against the identical target and cost tolerance of `1e-4`. It can spend multiple rounds of 24 restarts. It fits the incumbent first and calls HESSE on potential improvements. The different budgets and verification rules preclude attributing the differences to the local solver. For the blocked well, reaching the best **feasible** value counts as success. The earlier improvement test asked whether the search beat the original local fit.

| Case | Gradient | Engine and search | Pass / 8 | Median FCN | Median grad |
|---|---|---|---:|---:|---:|
| well | no | iminuit stable | 8 | 1330.5 | 0 |
| well | no | iminuit master | 8 | 1330.5 | 0 |
| well | no | Julia shared | 8 | 1330.5 | 0 |
| well | no | Julia adaptive | 8 | 2470.5 | 0 |
| well | yes | iminuit stable | 8 | 1270 | 61 |
| well | yes | iminuit master | 8 | 1270 | 61 |
| well | yes | Julia shared | 8 | 1118.5 | 138 |
| well | yes | Julia adaptive | 8 | 1694.5 | 262 |
| blocked_well | no | iminuit stable | 8 | 1340.5 | 0 |
| blocked_well | no | iminuit master | 8 | 1340.5 | 0 |
| blocked_well | no | Julia shared | 8 | 1340.5 | 0 |
| blocked_well | no | Julia adaptive | 8 | 1266.5 | 0 |
| blocked_well | yes | iminuit stable | 8 | 1293 | 57 |
| blocked_well | yes | iminuit master | 8 | 1293 | 57 |
| blocked_well | yes | Julia shared | 8 | 1114 | 138 |
| blocked_well | yes | Julia adaptive | 8 | 710 | 105.5 |
| tilted_himmelblau | no | iminuit stable | 8 | 1551.5 | 0 |
| tilted_himmelblau | no | iminuit master | 8 | 1551.5 | 0 |
| tilted_himmelblau | no | Julia shared | 8 | 1556.5 | 0 |
| tilted_himmelblau | no | Julia adaptive | 8 | 4428 | 0 |
| tilted_himmelblau | yes | iminuit stable | 8 | 1386.5 | 82.5 |
| tilted_himmelblau | yes | iminuit master | 8 | 1386.5 | 82.5 |
| tilted_himmelblau | yes | Julia shared | 8 | 1049.5 | 135 |
| tilted_himmelblau | yes | Julia adaptive | 8 | 1697.5 | 300.5 |
| coupled_rastrigin | no | iminuit stable | 0 | 3263.5 | 0 |
| coupled_rastrigin | no | iminuit master | 0 | 3263.5 | 0 |
| coupled_rastrigin | no | Julia shared | 0 | 3263 | 0 |
| coupled_rastrigin | no | Julia adaptive | 8 | 7837.5 | 0 |
| coupled_rastrigin | yes | iminuit stable | 0 | 2940 | 84 |
| coupled_rastrigin | yes | iminuit master | 0 | 2940 | 84 |
| coupled_rastrigin | yes | Julia shared | 0 | 2126.5 | 209.5 |
| coupled_rastrigin | yes | Julia adaptive | 8 | 3887.5 | 453 |

## Change the origin

[translation.jl](translation.jl) adds a constant to all free coordinates, their starting values and their bounds, then subtracts the same constant inside the objective and gradient. It leaves step sizes, fixed values, RNG seeds, strategy and stopping rules unchanged. The local values barely change. The shifted Rastrigin runs still report valid results. [The perturbation rule](https://github.com/fkguo/NativeMinuit.jl/blob/af707a511454d7b9b5161fc8c7aa7c207cdbd9aa/src/global_min.jl) uses the largest of the parameter magnitude, local error and a floor, then clips perturbed points to bounds. A translation changes that proposal distribution. These four cases do not establish which restart distribution works best on arbitrary fits.

| Case | Gradient | Shift | Local value | Valid / 8 | Pass / 8 | Median FCN | Median grad |
|---|---|---:|---:|---:|---:|---:|---:|
| well | no | 0 | 0.654148 | 8 | 8 | 2470.5 | 0 |
| well | yes | 0 | 0.654146 | 8 | 8 | 1694.5 | 262 |
| well | no | 10 | 0.654148 | 8 | 8 | 3286 | 0 |
| well | yes | 10 | 0.654146 | 8 | 8 | 2008.5 | 299 |
| well | no | -10 | 0.654148 | 8 | 8 | 3304.5 | 0 |
| well | yes | -10 | 0.654146 | 8 | 8 | 2066.5 | 304.5 |
| well | no | 100 | 0.654148 | 8 | 8 | 3473.5 | 0 |
| well | yes | 100 | 0.654146 | 8 | 8 | 2002.5 | 299.5 |
| blocked_well | no | 0 | 0.654148 | 8 | 8 | 1266.5 | 0 |
| blocked_well | yes | 0 | 0.654146 | 8 | 8 | 710 | 105.5 |
| blocked_well | no | 10 | 0.654148 | 8 | 8 | 1656 | 0 |
| blocked_well | yes | 10 | 0.654146 | 8 | 8 | 644 | 83.5 |
| blocked_well | no | -10 | 0.654148 | 8 | 8 | 1661.5 | 0 |
| blocked_well | yes | -10 | 0.654146 | 8 | 8 | 647.5 | 85 |
| blocked_well | no | 100 | 0.654148 | 8 | 8 | 1730 | 0 |
| blocked_well | yes | 100 | 0.654146 | 8 | 8 | 610 | 76 |
| tilted_himmelblau | no | 0 | 0.4399 | 8 | 8 | 4428 | 0 |
| tilted_himmelblau | yes | 0 | 0.44 | 8 | 8 | 1697.5 | 300.5 |
| tilted_himmelblau | no | 10 | 0.4399 | 8 | 8 | 3588 | 0 |
| tilted_himmelblau | yes | 10 | 0.44 | 8 | 8 | 1952.5 | 328.5 |
| tilted_himmelblau | no | -10 | 0.4399 | 8 | 8 | 3601.5 | 0 |
| tilted_himmelblau | yes | -10 | 0.44 | 8 | 8 | 2008 | 335.5 |
| tilted_himmelblau | no | 100 | 0.4399 | 8 | 8 | 4201 | 0 |
| tilted_himmelblau | yes | 100 | 0.44 | 8 | 8 | 2070 | 320 |
| coupled_rastrigin | no | 0 | 44.773 | 8 | 8 | 7837.5 | 0 |
| coupled_rastrigin | yes | 0 | 29.9476 | 8 | 8 | 3887.5 | 453 |
| coupled_rastrigin | no | 10 | 44.773 | 8 | 0 | 6282.5 | 0 |
| coupled_rastrigin | yes | 10 | 29.9476 | 8 | 0 | 5162.5 | 712 |
| coupled_rastrigin | no | -10 | 44.773 | 8 | 0 | 4740 | 0 |
| coupled_rastrigin | yes | -10 | 29.9476 | 8 | 0 | 5910 | 830.5 |
| coupled_rastrigin | no | 100 | 44.773 | 8 | 0 | 3418.5 | 0 |
| coupled_rastrigin | yes | 100 | 29.9476 | 8 | 0 | 3315.5 | 387 |

### Additional Rastrigin seeds 9 through 72

| Case | Gradient | Shift | Local value | Valid / 64 | Pass / 64 | Median FCN | Median grad |
|---|---|---:|---:|---:|---:|---:|---:|
| coupled_rastrigin | no | 0 | 44.773 | 64 | 64 | 9087 | 0 |
| coupled_rastrigin | yes | 0 | 29.9476 | 64 | 63 | 3787.5 | 468.5 |
| coupled_rastrigin | no | 10 | 44.773 | 64 | 0 | 6263.5 | 0 |
| coupled_rastrigin | yes | 10 | 29.9476 | 64 | 0 | 4407.5 | 602.5 |
| coupled_rastrigin | no | -10 | 44.773 | 64 | 0 | 6222 | 0 |
| coupled_rastrigin | yes | -10 | 29.9476 | 64 | 0 | 5933 | 801.5 |
| coupled_rastrigin | no | 100 | 44.773 | 64 | 0 | 3401 | 0 |
| coupled_rastrigin | yes | 100 | 29.9476 | 64 | 0 | 4404 | 528.5 |

## Reproduce

Activate the [Python environment](README.md#replay-and-extend). Use Julia 1.13.5 and a local clone of [NativeMinuit.jl](https://github.com/fkguo/NativeMinuit.jl). Set `native_repo` to that clone. A source archive and the [pinned environment](native.Manifest.toml) keep the checkout unchanged.

```sh
out=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/paired-starts
mkdir -p "$out/native"
git -C "$native_repo" archive af707a511454d7b9b5161fc8c7aa7c207cdbd9aa | tar -xf - -C "$out/native"
cp native.Manifest.toml "$out/native/Manifest.toml"
export JULIA_DEPOT_PATH="$out/julia-depot:" JULIA_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
julia --startup-file=no --project="$out/native" -e 'using Pkg; Pkg.instantiate()'
python paired.py "$out" --action prepare
python paired.py "$out" --action python
julia --startup-file=no --project="$out/native" paired.jl "$out/starts.csv" > "$out/julia.csv"
julia --startup-file=no --project="$out/native" translation.jl > "$out/translation.csv"
julia --startup-file=no --project="$out/native" translation.jl 9 72 coupled_rastrigin > "$out/translation-heldout.csv"
python paired.py "$out" --action report
```

For the additional ROOT snapshot, repeat the Python replay with `--version master` in the matching environment and the report with `--extra master`. The unshifted numerical records are checked against the [original experiment](../ports/multistart-results.csv). The 1,600 Julia local records, all 200 original records and 288 translation records reproduced byte for byte in a second run on this machine. Different builds can follow different floating-point paths.
