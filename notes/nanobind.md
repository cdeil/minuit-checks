# iminuit with nanobind instead of pybind11: an experiment

2027-01-02. The bindings of iminuit (29 C++ files, 1,700 lines) were ported to [nanobind](https://github.com/wjakob/nanobind) 3.1 on a local branch, to see whether it works and what it would bring. Nothing was filed.

## Result

**It works. We would not switch now.** The unchanged test suite passes on macOS, Linux, free-threaded Python 3.14 and PyPy 3.11, and so do stubtest and the hooks. But it fixes no problem that users report, and it changes every binding file.

| macOS arm64, Python 3.14 | pybind11 3.1 | nanobind 3.1 |
|---|---:|---:|
| Full build, 4 jobs | 17 to 27 s | 11 to 13 s |
| Size of the module | 805 kB | 551 kB |
| Call of a trivial cost function | 0.21 µs | 0.10 µs |
| Small fit, 2 / 10 parameters | 24.9 / 147 µs | 21.3 / 123 µs |
| `LeastSquares` fit, 20 / 1000 points | 78.5 / 124 µs | 73.6 / 119 µs |
| Free-threaded: fits per ms with 1 / 4 threads | 31 / 46 | 39 / 88 |

A second, independent build confirmed the size, the tests (1,575 passed), and the faster call and small fit (0.16 against 0.28 µs, 18.7 against 22.2 µs on a busier machine). On Linux the `LeastSquares` fit shows no clear gain.

| For nanobind | Against |
|---|---|
| Fewer wheels: with the stable ABI one wheel passed all tests on Python 3.12 to 3.15, about 40 wheels instead of 73. pybind11 cannot use the stable ABI | +668 −440 lines in 29 files; open pull requests that touch the bindings would need rework |
| Smaller module, faster build, less overhead per call | `nb::ndarray` was slower for array cost functions; 57 lines that call the NumPy C API directly were needed |
| Better scaling with threads on free-threaded Python | Small changes of behaviour: `m.throw_nan = np.True_` raises `TypeError`, error texts differ, warnings about live objects at exit unless switched off |
| | Its main CMake function cannot build the iOS library; not solved. No subinterpreters |

Not run: Windows, musllinux, iOS, Pyodide, conda, cibuildwheel.

## Modernising the current bindings

An earlier check said that nothing is worth changing. That holds for C++ syntax and for the features of pybind11 3: C++20 and C++23 compile and pass, gain nothing and make the wheel larger (434 to 459 kB), and Minuit2 requires C++17. Two things came out of the new check:

- **A memory leak.** If the cost function refers back to its `Minuit` object, for example as a method of a class that stores it, neither is ever freed: [0 of 20 such models](nanobind_leak.py) are freed, 20 of 20 with a 27-line fix ([iminuit#1419](https://github.com/scikit-hep/iminuit/pull/1419)) that shows the functions to the garbage collector. No cost in speed.
- **Rare:** loading a pickle of protocol 0 or 1 ends Python. The default protocol is 5. Unpickling of the parameter state relies on the memory layout of a Minuit2 class, which only a constructor or setters in Minuit2 could replace.
