# A failed MINOS scan can already have seen the better minimum

In the [30,000 two-well fits](../../oblique-wells.cxx) at seed 949, the [continuation](../README.md) accepts 481 wrong sides where ordinary double MINOS is right. On **480 of the 481**, double MINOS reaches the better well on its first conditional fit. The rounded scan also reaches it in 356 cases on macOS and 358 on Linux before giving up. The retry starts again near the parent and loses this information.

**Use old coordinates to test a proposed crossing.** A single lower function value at the same fixed coordinate disproves the proposed conditional minimum. Failure to find a lower value says much less. This experiment still misses a large fraction of the competing wells.

## One trace

For the first fit on macOS the correct upper endpoint is 1.97772777. The lower branch switches from the parent well with rise x² to a second well with rise `c + (1 − r) x²` when `x² > c/r`. The cost and rate c and r are generated per fit.

| Upper scan | x | Rise in Up |
|---|---:|---:|
| First rounded conditional | 1.004092 | 0.367737 |
| Next conditional, marked invalid | 1.655789 | 0.747742 |
| Original continuation, marked valid | 0.999972 | about 1 |
| Re-evaluate the earlier nuisance coordinates at the same x | 0.999972 | lower by 0.633972 |
| Restart on that branch | 1.977389 | about 1 |

[Instrumenting the original conditional fits](instrument.py) records when they reached the other well. The double scan takes an initial displacement from the parent covariance. Setting only this displacement to zero cuts the number of target sides that reach the better well from 481 to 132 on macOS. Multiplying it by 0.5 or 1.5 gives 152 and 440 respectively. A successful original status is unnecessary for this diagnostic. Only 121 of the 356 earlier visits on macOS and 122 of 358 on Linux have a valid fit in the other well.

## Cost and false acceptances

[Check the candidate](challenge.inc) after obtaining a proposed endpoint. Require a measured decrease of at least the larger of 0.02 Up and eight estimated noise units. In the detection runs this invalidates the side. In the repair runs, discard the previous bracket and try one restart from the better point within the same evaluation allowance.

- `W` re-evaluates up to two nearby saved nuisance vectors. This uses the finite coordinates of a failed fit only as a proposed test point.
- `WG` also probes signed, correlated directions at 0.5, 1 and 2 conditional error scales when a final unclipped directional curvature is below 80% of its parent-scaled value.
- `WRE` tries the wider probes unconditionally and adds covariance predictions and extrapolations.

The first three outcome columns refer to the 481 target sides. An invalid side is a refusal to report an interval. The last column charges both sides on all 30,000 fits against 3,323,012 original continuation calls on macOS and 3,323,141 on Linux.

| Method | Repaired, Mac / Linux | Invalid | Still wrong | Extra FCN, Mac / Linux |
|---|---:|---:|---:|---:|
| W detection | 0 / 0 | 371 / 372 | 110 / 109 | 23,057 / 22,698 |
| WG detection | 0 / 0 | 450 / 450 | 31 / 31 | 66,978 / 66,553 |
| WRE detection | 0 / 0 | 461 / 461 | 20 / 20 | 199,477 / 199,097 |
| W repair | 256 / 259 | 115 / 113 | 110 / 109 | 211,022 / 211,028 |
| WG repair | 288 / 290 | 162 / 160 | 31 / 31 | 367,404 / 367,299 |
| WRE repair | 289 / 291 | 172 / 170 | 20 / 20 | 626,389 / 626,274 |

On the targets, median FCN per side moves from 75 to 77 with WG detection and 113 with repair on macOS. The corresponding Linux figures are 76, 77 and 113. These late checks preserve the 830 and 829 correct recoveries in the entire oblique panel. Moving W earlier in the walk invalidates 61 of them on each system. The Linux panel has one existing reported-count discrepancy. The FCN totals use measured calls.

For the Gaussian and Poisson likelihoods at seeds 0–1,999, WG repair preserves all earlier valid sides and all 14,477 and 14,528 new sides exactly. The cost increases by 3,133 Gaussian and 11,999 Poisson evaluations on macOS, 3,128 and 12,223 on Linux. These are counts for MINOS only.

## Held-out cases

[Repeat with seed 193](holdout.sh), 12,000 fits per shape, and a separate 960-fit panel with a remote third well. On macOS, WG repairs 55, rejects 31 and misses 5 of 91 target sides in the first new panel. Stretching the nuisance coordinate gives 49 / 20 / 4. Compressing it gives 5 / 53 / 6. On Linux the corresponding counts are 55 / 31 / 5, 50 / 20 / 4 and 6 / 52 / 6.

The favorable results on those subsets do not generalize. In the remote-well test, default double also fails the accuracy test on all 349 newly accepted bad sides. WG rejects 48 and misses **301** on both machines. Across the original 30,000 fits, WG repair still accepts 13,516 wrong sides on macOS and 13,514 on Linux. This rules out using these probes as a certificate of a global crossing.

## Replay

After [the full 2,000-seed build](../README.md#replay-outside-the-checkout), run from the repository root with the same `PYTHON` and `d`.

```sh
bash patches/root/profile-precision/scaled-path/witness/run.sh "$d"
cat "$d/witness/scores.txt"
```

[Trace classification](trace.py) · [Paired side counts](score.py) · [Evaluation counts for the selected sides](target_cost.py) · [Settings for all experiments](reproduce.sh)
