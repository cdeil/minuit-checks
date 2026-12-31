# Why the profile retries are still on hold

The [independent two-parameter check](axis/README.md) found a complete 12-point contour that dropped to 11 points with the [two-parameter retry](axis-retry-two.patch). The largest level error improved from 1.01608% to 0.00755%, but actual calls rose from 298 to 310. The held-out sample of 13,167 qualifying fits gained 376 complete contours and lost 25. No loss had every original vertex within 1% of the target.

The [general retry](axis-retry-all.patch) also needs tests for nuisance parameters. [Two-variable](tiny.cxx) and [projected](projected-tiny.cxx) examples keep these failures small. [Rejecting a shortfall](axis-shortfall.patch) changes which contours are returned. Check completeness and accuracy together before proposing any of these.

The [limit probe](probe.cxx) tests a crossing near a bound. For `x² + x⁴/8`, the unit crossing is about 0.948145, just inside an upper limit of 0.95. The [near-limit](minos-near-limit.patch) and [first-limit](minos-first-limit.patch) alternatives need a dedicated bounded grid.

Each patch is a separate experiment on ROOT `5a24534344`. Use the [standalone runner](../../root/validation-1231/README.md), copying each desired patch to the scratch `patches` directory. For the independent sweep, copy the `axis` sources and scripts into scratch before executing `run.sh` there. Pass the absolute standalone build directory as the first argument.

## Integrated test results

In ROOT with RooFit on Linux x86-64 with implicit multithreading, the four variants compared here matched the reference outcomes (737/738, HistFactory failing). On macOS arm64, `minos-first-limit` and `axis-retry-two` matched the reference (720/721). In the `minos-near-limit` and `axis-retry-all` runs the thread test `testRWLock` stalled and was stopped. Both runs had 719/721 passes. The extra failure remains unexplained. These results belong only to the experiments on this page. None is recommended for submission.
