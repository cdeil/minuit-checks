# A covariance check can reject an accurate profile on a convex likelihood

The experimental `profile-quartic` retry improves the float32 results on these two three-parameter likelihoods. Its covariance check still rejects an accurate crossing on a Gaussian quadratic and on a low-count Poisson likelihood. Both examples start at their exact minimum and succeed in the matched float64 and unbounded float32 controls. A separate count-one case doubles the number of inputs with nonfinite coordinates while returning the same two valid MINOS sides and no contour.

## Calibrated likelihoods

Use `F = C + x² + y² + g(r)` with `r = n − d + a x + b y` and `b = 0.5`. The likelihoods differ in the nuisance term `g`.

- Gaussian with `g(r) = r²`.
- Poisson with `g(r) = 2m (expm1(r/√m) − r/√m)`. This is twice the negative log-likelihood increase for observing count `m` with expected count `m exp(r/√m)`.

The change of coordinates from `(x,y,n)` to `(x,y,r)` is invertible. The Hessian in those coordinates is diagonal with entries `2`, `2` and `2` for the Gaussian or `2 exp(r/√m)` for the Poisson. Both likelihoods are smooth and strictly convex in the original coordinates and stay convex when restricted to `n ≥ 0`. Their exact minimum is `(0,0,d)` and the minimum value is `C`. In the local quadratic approximation at `Up = 1`, the true standard errors for `x` and `y` are one and the true nuisance standard error is `√(1+a²+b²)`.

At fixed `x,y`, the best nuisance is `n = d − a x − b y` when unbounded and `n = max(0, d − a x − b y)` when bounded. This gives the exact contour profile `x² + y² + g(max(0, a x + b y − d))` with the bound, and `x² + y²` without it. To score one MINOS coordinate `t`, let `u` denote the other plotted coordinate, `q = s t − d` with `s` the slope for `t`, and `v` the slope for `u`. For `q ≤ 0` or no bound, the conditional optimum has `u = 0`. Otherwise it lies between `−q/v` and zero and solves `2u + v g′(q + vu) = 0`. The Gaussian solution is `u = −vq/(1+v²)`. [The scorer](score.py) bisects the strictly increasing derivative for the Poisson and bisects the exact profile to find the crossing. It checks the Gaussian reduction, the active bound and the remaining derivative at the Poisson crossing and four roots computed independently with 65-digit arithmetic.

The grid crosses each likelihood with offsets `0, 64, 256, 1024, 4096`, slopes `a = 0.35, 0.90, 1.80`, nuisance distances `d = 0.05, 0.20, 0.60, 1.50`, both bound settings and two starts. The shifted start is `(0.15, −0.09, d + 0.20)`. Initial steps are 0.20 times the true local standard errors. Each Poisson count `m = 1, 4, 16` uses the same local curvature calibration. Bounded distances from the minimum to the limit range from 0.024 to 1.280 nuisance standard errors. Each point runs once with float32 arithmetic and declared precision `1e-7`, and once with float64 arithmetic and default precision. The probe calls standalone MIGRAD once, and on a valid fit calls MINOS on both plotted parameters and requests eight contour points at `ΔF = 1`.

## Two false rejections

Both bounded float32 parent fits below stay at the exact minimum to roundoff and report covariance status 3. The Gaussian parent has variances `(1.164, 1.050, 2.584)` compared with the exact `(1,1,2.06)`. The Poisson parent has variances `(1.075, 1.167, 1.727)` compared with `(1,1,1.3725)`. The selected MINOS crossings both have an interior nuisance optimum. Covariance probes around those optima can still encounter the bound.

| Model, bounded float32 | Failed MINOS side | Exact coordinate | Valid sides, base → retry | Contour vertices, base → retry | Contour FCN calls, base → retry |
|---|---|---:|---:|---:|---:|
| Gaussian, `C=64, a=0.90, d=0.60` | upper `y` | 1 | 3 → 3 | 0 → 0 | 155 → 258 |
| Poisson, `m=4, C=64, a=0.35, d=0.60` | lower `x` | −1 | 1 → 3 | 0 → 0 | 40 → 255 |

For the Gaussian, the true nuisance optimum is `n=0.1` at the upper `y` crossing. The retry verifies `y=0.9999338669`, with FCN `64.99999237` and EDM `2.06e-5`. The final conditional fit has `x=0.00488993`, `n=0.08543538`. As it probes a covariance direction in the two free coordinates, the lower limit shortens one displacement. The two measured rises divided by the squared displacement multiples are 2.097 and 1.175. Their ratio of 1.786 exceeds the check's 1.6 cutoff. The shortened displacement is sensitive to the residual gradient in the accepted conditional fit. With the bound removed, float32 returns eight contour vertices in 200 FCN calls. Bounded float64 returns eight in 351. Both controls have finite coordinates on every callback.

For Poisson count four, the exact nuisance optimum is `n=0.95` at the lower `x` crossing. The retry verifies `x=−1.000001009` with FCN 65 and EDM `1.02e-6`. The final fit has `y=0.00040489`, `n=0.94950564`. The four normalized rises along the nuisance coordinate, with the negative displacements clipped by the bound, are 0.947, 1.207, 0.884 and 1.460. The ratio of 1.651 again exceeds the 1.6 cutoff. These rises measure the genuine asymmetric curvature of the smooth exponential likelihood. Unbounded float32 and bounded float64 return eight vertices, in 491 and 344 FCN calls respectively. Bounded float64 makes 15 calls with nonfinite coordinates during contouring and returns vertices within `1.8e-5` of the exact profile level.

For Poisson count one, `C=64, a=0.35, d=0.05`, the bound is 0.043 nuisance standard errors from the exact parent. Both float32 builds reject the lower `x` and `y` sides and return no contour. Base makes 140 FCN calls during the contour, with 9 nonfinite inputs and 2 nonfinite returns from finite inputs. The retry makes 238 calls, with 18 and 3 respectively. It leaves the two valid upper endpoints identical. On this example unbounded float32 still misses the lower `x` side, while bounded float64 returns all four accurate sides and eight vertices in 453 contour calls, with finite coordinates on every callback.

## Grid results

The 960 float32 cases give 714 valid parent fits, 567 of which report covariance status 3. Each build has identical parent fits. Counts of complete contours require eight finite distinct vertices. The probe measures actual FCN calls, including calls on failed operations, and they agree with MINUIT's reported counts for every operation.

| Likelihood | Valid parents | MINOS sides, base → retry | Complete contours, base → retry |
|---|---:|---:|---:|
| Gaussian | 226 | 840 → 890 | 157 → 195 |
| Poisson count 1 | 158 | 275 → 276 | 45 → 45 |
| Poisson count 4 | 157 | 388 → 423 | 65 → 80 |
| Poisson count 16 | 173 | 519 → 624 | 78 → 127 |
| Total | 714 | 2,022 → 2,213 | 345 → 447 |

All 2,022 previously valid sides and all 345 previously complete contours retain their coordinates. Of the 191 new valid sides, 139 come from bounded cases. Their largest coordinate error is 0.264% of the exact displacement, and their largest level error is 0.526% of `Up`. Of the 102 new complete contours, 82 come from bounded cases. Their largest vertex level error is 0.798% of `Up`. The baseline already returns two sides and eight complete contours with level errors above 3% of `Up`. Their largest errors are 73.3% and 18.3% respectively, and the retry reproduces these records' coordinates. The largest exact objective gap of a valid float32 parent is 0.0210 times `Up`.

The fit calls total 49,478 per build. MINOS calls rise from 143,953 to 189,766, and contour calls rise from 210,063 to 305,744. MINOS calls with nonfinite inputs rise from 1,102 to 1,135, and contour calls with nonfinite inputs rise from 748 to 772. The scorer counts nonfinite inputs separately from overflow or another nonfinite return on a finite input.

The builds reproduce every float64 record, including calls. All 960 parents are valid. Both produce 3,836 out of 3,840 MINOS sides and 955 complete contours. One shared side and its corresponding contour miss the exact level by 6.67% of `Up`. The exact profiles remain the accuracy reference at both arithmetic precisions.

## Linux check

The same 960 float32 problems on Linux x86-64 gave 714 valid parents. The retry increased sides from 2,026 to 2,218 and complete contours from 346 to 449. All previously valid sides and complete contours retained their coordinates. Three old sides and nine old contours missed the 3% level check. Every new result passed. The worst new side level error was 0.526% of `Up` and the worst new vertex error was 0.798%. MINOS used 143,900 → 189,600 calls and contours 210,978 → 307,178. Inputs with nonfinite coordinates increased from 1,246 to 1,279 in MINOS and 746 to 770 in contours. All 960 double records matched, including the shared failure of the 3% level check.

The [two-well trial](../curvature/README.md) shows that the same check can also accept a point a long way from the required endpoint.

## Reproduce

The detailed traces above use macOS arm64 and Apple Clang 21.0.0. First [build the two standalone libraries](../curvature/README.md#replay) for ROOT `5a24534344` and the `profile-quartic` experiment. Run from the repository root.

```sh
q=$PWD/patches/root/profile-precision/smooth
probe=$PWD/patches/root/validation-1231/probe.sh
data=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}
build=$data/tasks/minuit2-validation
out=$data/tasks/profile-continuity-1231
mkdir -p "$out"
(
    cd "$build" || exit
    bash "$probe" base "$q/probe.cxx" "$out/base"
    bash "$probe" profile-quartic "$q/probe.cxx" "$out/profile-quartic" -DPROFILE_QUARTIC
)
"$out/base" > "$out/base.csv"
"$out/profile-quartic" > "$out/profile-quartic.csv"
python3 -B "$q/score.py" "$out"
for case_key in 0/64/90/60/1/0/1 4/64/35/60/1/0/1 1/64/35/5/1/0/1; do
    "$out/profile-quartic" "$case_key" trace > "$out/trace-${case_key//\//-}.log" 2>&1
    python3 -B "$q/score.py" "$out" "$case_key"
done
```

Case identifiers encode count, offset, `100a`, `100d`, bound, shifted start and float32 flag. Count zero selects the Gaussian. The last three fields are 0 or 1. In the Gaussian verification trace, FCN calls 238 and 239 are the two samples whose ratio fails. In the Poisson count-four trace, calls 293–296 give the four nuisance-axis samples. The trace prints their actual coordinates and model values.
