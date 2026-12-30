# Other implementations of MINUIT

A list of ports, rewrites and wrappers of MINUIT in other languages, collected on 2026-12-31 from a web search. It is a reading list for the review of Minuit2: where another implementation differs in its interface, its handling of state, its messages or its numerics, that can point to something worth changing upstream.

**What is checked:** every repository below exists on GitHub, and the files named in the text are there (checked on 2026-12-31). **What is not checked:** nothing here was built or run by us, apart from `minuit2-rs`. The descriptions and the timings come from the projects' own pages.

## Ports and rewrites with their own numerical code

These do not call the C++ library, so each one is an independent implementation to compare with.

| Project | Language | What it is | Last change | License | Interest for us |
|---|---|---|---|---|---|
| [fkguo/NativeMinuit.jl](https://github.com/fkguo/NativeMinuit.jl) | Julia | Port of Minuit2: MIGRAD, HESSE, MINOS, contours, SIMPLEX, SCAN; limits, fixed parameters, strategies; automatic differentiation; an interface modelled on iminuit | 2026-12 | LGPL-2.1 | High |
| [rob-c/pyminuit](https://github.com/rob-c/pyminuit) | Python | Two implementations in pure Python with NumPy: classic MINUIT with its command interface, and Minuit2 behind an interface compatible with iminuit. [rob-c/pyminuit2](https://github.com/rob-c/pyminuit2) holds the Minuit2 part | 2026-12 | GPL-3.0 | High |
| [machine-made/minuit2-rs](https://github.com/machine-made/minuit2-rs) | Rust | Port of Minuit2 | 2026-12 | LGPL-2.1 | Already compared here: [designs](minuit2-review/notes/rust-designs.md), [patches](patches/minuit2-rs/) |
| JMinuit (FreeHEP), copies in [chekanov/jas4pp](https://github.com/chekanov/jas4pp/tree/master/freehep/math/freehep-jminuit) and [JeffersonLab/hps-java](https://github.com/JeffersonLab/hps-java/tree/master/tracking/src/main/java/org/hps/minuit) | Java | Early port of Minuit2 with the same class names (`MnMigrad`, `MnHesse`, `MnMinos`, `MnContours`) | 2021 and 2026 | GPL-3.0, none stated | Medium: it branched from the C++ code many years ago |
| [empack/minuit2go](https://github.com/empack/minuit2go) | Go | Port made from the Java version (`pkg/VariableMetricBuilder.go`, `pkg/MnMigrad.go`, `pkg/MnContours.go`) | 2025-03 | none stated | Medium |
| [SciProgCentre/kmath](https://github.com/SciProgCentre/kmath/tree/main/kmath-optimization/src/commonMain/tmp/minuit) | Kotlin | MIGRAD, HESSE, MINOS, SIMPLEX, contours and scan, 71 files in a `tmp` source folder | 2026-12 | none stated | Low: looks parked, may not build |
| [aarchiba/pyminuit3](https://github.com/aarchiba/pyminuit3) | Python | Plan for a clean-room rewrite | 2015 | MIT | None: never developed |

Two of them document their own comparison with the C++ code, which is where to start reading:

- **NativeMinuit.jl** has a [fidelity audit against C++](https://github.com/fkguo/NativeMinuit.jl/blob/main/docs/dev/CPP_FIDELITY_AUDIT.md) (41 kB), [reference tests against C++ results](https://github.com/fkguo/NativeMinuit.jl/blob/main/test/test_cpp_oracle.jl) and a [benchmark protocol](https://github.com/fkguo/NativeMinuit.jl/blob/main/benchmark/readme_comparison.md). Its README reports MIGRAD timings against C++ Minuit2 6.24.0 on an Apple M3, after compilation and warm-up:

  | Problem | Julia | C++ |
  |---|---|---|
  | Quadratic, 4 parameters | 0.93 µs | 4.2 µs |
  | Rosenbrock, 2 parameters | 8.3 µs | 48 µs |
  | Rosenbrock, 10 parameters | 54 µs | 200 µs |
  | Gaussian likelihood, 2 parameters | 5.8 µs | 16 µs |
  | Gaussian likelihood, 10 parameters | 31 µs | 38 µs |

  These are the project's own numbers, against a C++ version from 2021. Repeating them against today's ROOT would be the fair comparison.
- **rob-c/pyminuit** has both MIGRAD versions in readable Python: [classic](https://github.com/rob-c/pyminuit/blob/main/src/pyminuit/program/migrad.py) and [Minuit2](https://github.com/rob-c/pyminuit/tree/main/src/pyminuit/minuit2). Pure Python is easy to instrument, and it could run in the browser next to the [WebAssembly builds](checks/wasm/) here.

## Wrappers around the Fortran or C++ code

Same numerics as MINUIT or Minuit2. They are of interest for their interface and packaging.

| Project | Language | Calls | Last change | Note |
|---|---|---|---|---|
| [JuliaHEP/Minuit2.jl](https://github.com/JuliaHEP/Minuit2.jl) | Julia | C++ Minuit2 through generated bindings | 2026-09 | Another way to bind and package the C++ library than pybind11 |
| [fkguo/IMinuit.jl](https://github.com/fkguo/IMinuit.jl) | Julia | iminuit | 2026-09 | |
| [alusiani/rminuit2](https://github.com/alusiani/rminuit2) | R | C++ Minuit2 through Rcpp | 2026-03 | Bundles standalone Minuit2, as iminuit does |
| [bruker-biosensors/minuit2.net](https://github.com/bruker-biosensors/minuit2.net) | C# | C++ Minuit2 through SWIG | 2026-12 | Replaces the stateful interface by a functional one; adds composite cost functions and cancellation |
| [statius/Minuit](https://github.com/statius/Minuit) | Mathematica | iminuit | 2019 | |
| [jinluchang/Minuit-haskell](https://github.com/jinluchang/Minuit-haskell) | Haskell | C++ Minuit2 | 2015 | |
| [jpivarski/pyminuit](https://github.com/jpivarski/pyminuit), [jpivarski/pyminuit2](https://github.com/jpivarski/pyminuit2) | Python | C++ | 2015, 2017 | Predecessors of iminuit |
| [piti118/RTMinuit](https://github.com/piti118/RTMinuit) | Python | ROOT `TMinuit` | 2012 | Predecessor of iminuit |
| [GooFit/Minuit2](https://github.com/GooFit/Minuit2) | C++ | Standalone copy of ROOT's Minuit2 | 2026-12 | The copy that iminuit bundles |

Outside GitHub: Fminuit, a MATLAB interface, and C-MINUIT, a C translation of the Fortran code. Not looked at.

## Lineage

- **Fortran MINUIT** → `TMinuit` in ROOT, a direct translation into C++; the classic half of rob-c/pyminuit follows it.
- **Minuit2** in C++, the object-oriented rewrite → JMinuit in Java → minuit2go in Go.
- **Minuit2** → minuit2-rs in Rust, NativeMinuit.jl in Julia, the Minuit2 half of rob-c/pyminuit.
- Where the Kotlin code comes from is not established.

`TMinuit` and Minuit2 are two code bases with different rules in places; the [comparison of both](minuit2-review/notes/ancestors-and-peers.md) lists rules that were lost on the way.

## What to look for

No rewrite in JavaScript, Swift, R, C#, MATLAB or Haskell was found; those languages have wrappers only.

Three questions go to every port and wrapper:

1. **Does it tell the caller more?** Minuit2 changes things without a trace: it moves a start value near a limit, and a failed contour returns no points and only prints a line. Does the other implementation record when a value was shifted, why a fit stopped, or what went wrong, as fields of the result, as a log, or as messages? Each such place is a candidate for a status field or a message in Minuit2, and for iminuit to show it.
2. **Does it have numerical tricks?** Places where its author knowingly left the C++ behaviour, as with the transformations between internal and external parameters here: the limit transformations, derivative steps, the stopping rules and the EDM, the covariance update, the correction to a positive-definite matrix, the line search, MINOS and contours. The fidelity audit of NativeMinuit.jl lists its deviations; each is a candidate defect or improvement in Minuit2. Ports that branched at different times also show when a behaviour entered Minuit2 or left it.
3. **Does it offer something on top that iminuit lacks?** High-level features around the minimizer: the Julia port names bootstrap, MCMC, profile bands, automatic differentiation and threaded gradients; the C# wrapper names composite cost functions and cancellation of a running fit. Which of these would be a real addition to iminuit, and how large would it be?

Where it is cheap, the same fits should run in each engine and the call sequences and results be compared.

Licenses matter for reading and comparing only in one way: code from the GPL projects must not be copied into a patch for ROOT, which is LGPL.
