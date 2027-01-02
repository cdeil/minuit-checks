# MINUIT Checks

| Website | Access |
|---|---|
| [christophdeil.com/minuit-checks](https://christophdeil.com/minuit-checks/) | public |

MINUIT finds the parameters that fit data best, and their uncertainties. This repository explains how it works, compares its implementations, and keeps track of problems and their fixes. The focus is on [ROOT Minuit2](https://github.com/root-project/root/tree/master/math/minuit2) and [iminuit](https://github.com/scikit-hep/iminuit).

## Start here

| You want to | Go to |
|---|---|
| see what was contributed, what is in review and what waits for a decision | **[Contribution log](contributions/README.md)**, or the [Issues page](https://christophdeil.com/minuit-checks/issues/) |
| see what waits for what, and what comes next | [Next steps](contributions/next-steps.md) |
| learn how MINUIT works | [How it works](https://christophdeil.com/minuit-checks/learn/) |
| know which code has what | [Implementations](https://christophdeil.com/minuit-checks/implementations/) |
| see what lmfit and Sherpa do differently, and what to learn from them | [lmfit and Sherpa](notes/lmfit-sherpa.md) |
| know what research and newer packages say about the defects we met, and what to try next | [Survey of the literature](notes/literature/README.md) |
| know whether a newer minimizer or a newer idea beats MIGRAD | **[MIGRAD against newer methods](https://christophdeil.com/minuit-checks/newer-methods/)**: six packages and five ideas on up to 5,087 fits |
| read the single experiments behind that page | [FUMILI before MIGRAD](notes/fumili-then-migrad/README.md), [early stops](notes/early-stops/README.md), [FUMILI after MIGRAD](notes/fumili-after-migrad/README.md), [newer packages](notes/modern-packages/README.md) |
| see why SciPy and MINUIT report different errors for the same fit | [A fitting tutorial from 2012](notes/old-fitting-tutorial/README.md) |
| see which memory errors the sanitizers and a code audit found in Minuit2 | [Memory errors](notes/memory-sweep/README.md) |
| know what was tried and did not work | [Experiments](notes/experiments.md) |
| test a change to Minuit2 | [Validation](validation/README.md) |
| get a difficult fit to work | [Fit cases](fit-cases/README.md) and the [skill for agents](skills/README.md) |

## Folders

| Folder | Content |
|---|---|
| [contributions](contributions/) | The log, the changes that are not filed yet, and their patches |
| [docs](docs/) | The website. GitHub Pages serves it from `main` |
| [notes](notes/) | One page per topic: [iminuit and Minuit2 compared](notes/iminuit-and-minuit2/README.md), [FUMILI](notes/fumili.md), [memory errors](notes/memory-sweep/README.md), [modernising Minuit2](notes/modernisation/README.md), [nanobind instead of pybind11](notes/nanobind.md), [MINUIT in FitBenchmarking](notes/fitbenchmarking/README.md), [function calls](notes/function-calls/README.md), [call counts of SciPy](notes/scipy-calls/README.md), [messages](notes/messages/README.md), [precision](notes/precision.md), [experiments](notes/experiments.md), [benchmarks](notes/benchmarks.md), [sums in cost functions](notes/summation.md), [limits](notes/minuit2-limits.md), [iminuit for maintainers](notes/maintainer-intro.md), [questions about its code](notes/code-notes.md) |
| [validation](validation/) | Scripts that compare a patched Minuit2 with the original |
| [checks](checks/) | Programs behind the website, including the WebAssembly builds |
| [fit-cases](fit-cases/) | Fits with known answers, and programs to run them |
| [ports](ports/) | Survey and tests of the other implementations |
| [minuit2-review](minuit2-review/) | Review of the Minuit2 interface |
| [skills](skills/) | Instructions for agents that fit with iminuit |
| [data](data/) | Recorded timings |
| [patches](patches/) | Short pages that keep old links from pull requests working |

Finished work is removed here once a pull request holds it. The Git history has everything. The state before the last large clean-up is [`8275e11`](https://github.com/cdeil/minuit-checks/tree/8275e11).

## Work on it

- **Log and tables.** Edit [contributions/log.json](contributions/log.json) or [codes.json](docs/implementations/codes.json), then run `python3 contributions/build.py`. With `--github` it compares the states with GitHub.
- **Links.** `python3 checks/links.py` finds broken ones.
- **Website.** `python3 -m http.server 8000 --bind 127.0.0.1 --directory docs`
- **Tests.** `node --test checks/*.test.mjs checks/*/*.test.mjs`. [checks/README.md](checks/README.md) says how to test all pages, and how to build the WebAssembly modules.
