# iminuit checks

Review of [iminuit](https://github.com/scikit-hep/iminuit) in December 2026: what is open, what can be cleaned up, and new measurements.
These are working notes, not an official document of the project. Nothing in here has been submitted yet unless it links to a pull request.

| Document | Content |
|---|---|
| [overview.md](overview.md) | Every open pull request and issue: date, assessment, next step |
| [ideas.md](ideas.md) | Problems found, workarounds that can go, missing tests, developer setup, type checking, CI. Starts with a plan of 30 small pull requests |
| [maintainer-intro.md](maintainer-intro.md) | iminuit in five minutes: architecture, build, CI, release |
| [benchmarks.md](benchmarks.md) | The numbers of the benchmark page, measured again |
| [summation.md](summation.md) | How precise the sums in the cost functions are, and what other projects do |
| [slots-downstream.md](slots-downstream.md) | Would four cost functions without an instance `__dict__` break users? A check of 245 repositories |
| [module-hiding.md](module-hiding.md) | Why the tests hide modules, whether that can go, and a simpler way |
| [minuit2-limits.md](minuit2-limits.md) | The Minuit2 limits fix: why the ROOT tests fail with it and which way to go |
| [code-notes.md](code-notes.md) | Seventeen questions from reading the code, each with an answer |
| [checks/](checks), [data/](data) | Scripts and timings behind the statements |

## In short

- **16 pull requests are open, 5 of them from contributors.** 43 were merged since 2026-12-17. Eight small ones for the last items of the review were opened on 2026-12-20. Every item of the review that describes wrong behaviour is now merged or has an open pull request: [status](overview.md#status-of-the-review-in-1192).
- **[#1175](https://github.com/scikit-hep/iminuit/pull/1175) is merged.** `UnbinnedNLL` fits with many points were 5–6 times slower than in 2022. The sum without the sort is as precise as before: [summation.md](summation.md).
- **The start value that moves near a limit comes from Minuit2.** The fix submitted there as [root-project/root#24707](https://github.com/root-project/root/pull/24707) fails tests of ROOT and is a draft; a narrower fix is evaluated in [minuit2-limits.md](minuit2-limits.md). State: [overview](overview.md#the-moved-start-value-1106-and-1260).
- **7 of 14 issues can be closed soon**, most by merging something or with a short answer. Two were closed on 2026-12-18 and two on 2026-12-19.
- **The release is already automatic.** It starts when `main` is moved forward to `develop`; there is no button and no manual tag.
- **The core is well tested**: of the mistakes put in on purpose, the tests noticed 79 % in Python and 85 % in C++. Plots, widgets, threads and the published wheels are the weak spots.

## Decisions needed

1. Custom integrators: close [#1126](https://github.com/scikit-hep/iminuit/pull/1126) and keep [#1115](https://github.com/scikit-hep/iminuit/issues/1115) open, as a maintainer suggested on 2026-12-18?
2. May the [old API](ideas.md#1-remove-old-api), deprecated since 2020–2023, be removed?
3. [iOS](ideas.md#why-is-there-an-ios-build): test it, reduce it or drop it?
4. [Pyrefly or ty](ideas.md#type-checking) instead of mypy?
5. Close the old feature requests that nobody works on ([#309](https://github.com/scikit-hep/iminuit/issues/309), [#660](https://github.com/scikit-hep/iminuit/issues/660), [#661](https://github.com/scikit-hep/iminuit/issues/661), [#695](https://github.com/scikit-hep/iminuit/issues/695))?

State: 2026-12-20, `develop` at [`29e8c2f`](https://github.com/scikit-hep/iminuit/commit/29e8c2f). The review was done with the help of AI (Claude Code).
