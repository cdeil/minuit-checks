# MINUIT Checks

[Explore the visual checks](https://christophdeil.com/minuit-checks/) for Fortran MINUIT, ROOT Minuit2, iminuit and minuit2-rs.

- [Replay a fit](https://christophdeil.com/minuit-checks/#algorithms) with recorded MIGRAD, SIMPLEX, HESSE and MINOS calls.
- [Why does 1.5 become 953.67?](https://christophdeil.com/minuit-checks/limits/) compares the actual Fortran, C++ and Rust routines, explains the two-sided guard and shows a narrower fix.
- [Trace the code](https://christophdeil.com/minuit-checks/#sources) and [read the papers](https://christophdeil.com/minuit-checks/#reading).

## Reproduce the checks

GitHub Pages serves `docs/` from `main`. There is no build step. From the repository root, run

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Open [the local site](http://127.0.0.1:8000/). To run the numerical tests and compiled comparison, use

```sh
node --test checks/minuit2-limits/math.test.mjs
checks/minuit2-limits/replay.sh
```

The replay uses Bash, curl, unzip, gzip, shasum, patch, gfortran, a C++17 compiler and rustc with edition 2024 support.
It downloads the [publisher's ACWH archive](https://data.mendeley.com/datasets/9xhf4zk3vr/1) and pinned upstream files,
verifies the compressed deck and compiles the transforms and their initialization code.
It runs [CERNLIB 96.03](https://github.com/apc-llc/cernlib/tree/ef83476ab09eed4972aff95685fcb27c24e6a18c/2006/src/packlib/minuit)
twice, changing only the precision of the argument to `ATAN` in the second run.
The publisher's licence applies to the ACWH archive.
Temporary files go under `$MINUIT_CHECKS_DATA/tasks` (default `~/data/minuit-checks/tasks`) and are removed at exit.

To regenerate [the call traces](docs/calls.json), run `python checks/trace.py` with iminuit installed.
The recording used a [development snapshot](https://github.com/scikit-hep/iminuit/commit/29e8c2f39c88085285e9d91cfe26d3a91a77ad69)
with the changes in [#1299](https://github.com/scikit-hep/iminuit/pull/1299), [#1300](https://github.com/scikit-hep/iminuit/pull/1300),
[#1301](https://github.com/scikit-hep/iminuit/pull/1301), [#1302](https://github.com/scikit-hep/iminuit/pull/1302)
and [#1304](https://github.com/scikit-hep/iminuit/pull/1304), Minuit2 6.42.00, Python 3.13 and Apple silicon.
Evaluation order and rounding can vary across builds.

## iminuit working notes

These independent review notes are snapshots from December 2026. See the [current pull requests](https://github.com/scikit-hep/iminuit/pulls)
and [issues](https://github.com/scikit-hep/iminuit/issues) for live status.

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
