# Alternative Minuit2 builds

Each file here applies to ROOT `5a24534344` on its own. Use [the catalog](../../root/validation-1231/catalog.tsv) to select the exact source for a measurement. These files preserve **experiments**, including failed and superseded attempts.

- `edm-refit`, `edm-reset` and `edm-repeat` are historical retries to compare with [reseeding](../../root/edm/edm-reseed.patch). All three fail some of the reduced-budget examples in the [independent check](../independent/README.md).
- `posdef-cancellation`, `diagonal-shift`, `minos-needs-covariance` and `hesse-edm-goal` help reproduce earlier failures. The numerical and status checks are in the same report. `contour-steps` is an earlier search experiment.
- `migrad-only` is the early stacked variant. Use the independent [outer-machine-limit](../../root/migrad-machine-limit/outer/outer-machine-limit.patch) for the numerical comparison. Both have known false successes.
- `checked-import`, `import-minimum`, `restored-state` and `seed-evaluated` are intermediate interface designs. See the [API comparisons](../../root/interface/recheck/README.md).
- `combined-fallback-calls` and `fumili-exit-calls` here isolate the counting changes. The [solver comparisons](../solvers/README.md) also use them with the numerical changes.
- `fit-diagnostics` is the joint warning-level trial. See the [separate decisions](../messages/README.md).
- `mpi-calls` and `mpi-c-api` include earlier steps of the [MPI experiments](../mpi/README.md).
- `weighted-adapter`, `protected-score`, `finite-curvature` and `weighted-gradient` are complete builds for the integrated [weighted fits](../weighted/results.md) and [likelihood comparisons](../likelihood/results.md). Their individual changes have smaller patches next to those measurements.
