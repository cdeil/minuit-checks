# Fortran MINUIT 96.03 in WebAssembly

[The driver](driver.F) calls the original [CERNLIB routines](https://github.com/apc-llc/cernlib/tree/ef83476ab09eed4972aff95685fcb27c24e6a18c/2006/src/packlib/minuit)
directly. The two-sided round trip goes through MNINIT, MNEXIN, MNPINT and MNINEX.
The compiled source is the 96.03 release. The earlier ACWH deck is used only by
the separate [native comparison](../../minuit2-limits/replay.sh).

The fit has two free parameters, step sizes 0.1, UP = 1 and strategy 1.
The driver selects the same starting tolerance and call budget as MNEXCM.
HESSE and MINOS run after MIGRAD and show only subsequent calls. MINOS errors
are signed offsets. SIMPLEX returns its working step sizes in the error fields
and has no covariance. This demonstration omits the interactive command parser
and the automatic restart if MINOS discovers a new minimum.

## Rebuild and compare

Use Bash, curl, shasum, tar, unzip, make, a C compiler, gfortran, Emscripten and
Node 22 or newer. From the repository root, run

```sh
source ~/code/oss/emsdk/emsdk_env.sh  # adjust for your installation
checks/wasm/fortran/build.sh
```

The build downloads the pinned Netlib f2c translator, reads the
[corresponding sources](../../../docs/wasm/licenses/fortran/sources.zip),
rebuilds [fortran.wasm](../../../docs/wasm/fortran.wasm) and runs the
[comparison](check.mjs). Use `build.sh --refresh-sources` with zip installed
to regenerate the source bundle from the upstream archives. Scratch files go
under `$MINUIT_CHECKS_DATA/tasks/wasm-fortran` (default `~/data/minuit-checks/tasks/wasm-fortran`).

The tests compare three limit conversions with [the native fixture](../../../docs/limits/native.json).
For two starting points, they compare every displayed call, final values, errors,
covariance and MINOS intervals with a fresh gfortran build. Absolute and relative
tolerances are both 1e-10. Reference tools were gfortran 16.2 and Emscripten 6.0.0.
Different math libraries can affect the search path.

## Translation details

The Fortran sources remain unchanged. f2c translates a single preprocessed
unit to share COMMON blocks. Its `-r -R` options preserve the single-precision
ATAN in MNINIT. The build aligns two generated string declarations with the
void return types in libf2c. [The C bridge](bridge.c) discards formatted
diagnostics and sends each objective evaluation directly to JavaScript.
Each run gets its own WebAssembly instance to isolate the Fortran state.
See [licence and source notices](../../../docs/wasm/licenses/fortran/NOTICE.txt).
