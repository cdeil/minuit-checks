# What crosses the Python boundary?

[Run the probe](probe.py) with the public wheel. It uses two analytic quadratics and no external data.

```sh
uv run --isolated --python 3.14 --with iminuit==2.33.0 --with numpy==2.4.6 --with scipy==1.18.0 python checks/architecture/probe.py
```

I also built [iminuit 382dc9c](https://github.com/scikit-hep/iminuit/tree/382dc9c54cd93ac9aa3e250bfe1020241637b0a4) with its [GooFit submodule](https://github.com/GooFit/Minuit2/tree/035820a70b41c3e29dafa1ea564b884b56ef0599). Both builds reported version 2.33.0 and gave the same output on macOS arm64 with CPython 3.14.10. Exact call counts may vary by build.

## Which count do I want?

The fit starts at (0, 0) for F = (x − 1)² + (y − 2)² with an analytic gradient. The first two columns count entry into the Python functions. The others read the public API after each operation on the same fit.

| Operation | New cost calls | New gradient calls | m.nfcn | m.ngrad | m.fmin.nfcn | m.fmin.ngrad |
|---|---:|---:|---:|---:|---:|---:|
| MIGRAD | 24 | 1 | 24 | 1 | 24 | 1 |
| HESSE | 10 | 0 | 34 | 1 | 34 | 1 |
| MINOS for x | 12 | 0 | 46 | 1 | 46 | 1 |
| profile, 7 points | 7 | 0 | 53 | 1 | 46 | 1 |
| mnprofile, 7 points | 42 | 1 | 95 | 2 | 46 | 1 |
| mncontour, 8 points | 88 | 0 | 183 | 2 | 46 | 1 |

- **All work since reset.** `m.nfcn` and `m.ngrad` match the callbacks throughout. Save the difference before and after a call to measure that step.
- **Minimum summary.** `m.fmin` includes the [MINOS update](https://github.com/scikit-hep/iminuit/blob/382dc9c54cd93ac9aa3e250bfe1020241637b0a4/src/iminuit/minuit.py#L1727-L1730). Subsequent scans leave that summary alone. `m.merrors["x"].nfcn` gives 12 for MINOS alone.
- **Argument lifetime.** [The scalar path](https://github.com/scikit-hep/iminuit/blob/382dc9c54cd93ac9aa3e250bfe1020241637b0a4/src/fcn.cpp#L78-L103) passed Python floats. With one vector argument and numerical gradients, all 20 callback arrays owned their data. The retained first array still contained [0, 0] after the fit. Any future buffer reuse should preserve the lifetime callers expect.

## Who sees the messages?

Setting `first.print_level = 2` made `second.print_level` read 2 on the same thread. A fresh worker reading the second object saw 0. Running the second fit on the original thread wrote to redirected Python stdout. Restoring the previous value in a `finally` block restored both objects. The probe makes no concurrent fits.

The binding uses [MnPrint's thread-local level](https://github.com/GooFit/Minuit2/blob/035820a70b41c3e29dafa1ea564b884b56ef0599/src/MnPrint.cxx#L79-L85) and [pybind11::print](https://github.com/scikit-hep/iminuit/blob/382dc9c54cd93ac9aa3e250bfe1020241637b0a4/src/printimpl.cpp). A documented, nestable temporary level could help notebook users. It should specify what happens when one fit starts another.

## Does changing the contour algorithm help?

Use the [unit-circle problem](../profiles/) with z free. For two displayed parameters, `cl = 1 − exp(−1/2)` requests a cost increase of one. Drop the repeated vertex that closes each curve. Count only calls after MIGRAD.

| [mncontour path](https://github.com/scikit-hep/iminuit/blob/382dc9c54cd93ac9aa3e250bfe1020241637b0a4/src/iminuit/minuit.py#L2240-L2266) | Points | Outside 1% in cost | Largest absolute miss | Calls |
|---|---:|---:|---:|---:|
| C++ default | 8 | 0 | 2.22 × 10⁻¹⁶ | 220 |
| Experimental | 8 | 0 | 0.0000588 | 512 |
| C++ default | 64 | 24 | 0.0154663 | 1,052 |
| Experimental | 64 | 0 | 0.0000588 | 4,096 |

The default path reproduces the standalone C++ result. The experimental algorithm gives a useful independent cross-check here. The cost in calls and the small scope of this test argue for comparing more shapes before considering a change of default.
