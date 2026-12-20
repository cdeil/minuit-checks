# Show the interactive example without launching Qt

[Two-line proposal](interactive.patch) for [iminuit e030ff1](https://github.com/scikit-hep/iminuit/blob/e030ff15a06f50a7f15a3da3422aaa91869c427e/src/iminuit/minuit.py#L2515-L2532). Found while checking the [FAQ example](../scaling/).

The Matplotlib `plot` directive runs [the example](https://github.com/scikit-hep/iminuit/blob/e030ff15a06f50a7f15a3da3422aaa91869c427e/doc/plots/interactive.py#L20-L22) to obtain a static figure. Outside a notebook with PySide6 installed, `m.interactive(viz)` opens the [Qt event loop](https://github.com/scikit-hep/iminuit/blob/e030ff15a06f50a7f15a3da3422aaa91869c427e/src/iminuit/qtwidget.py#L378-L385). A local documentation build then waits for the window to close. Offscreen mode hides the window but still waits. This observation is specific to a local environment with working Qt.

Use a literal include for this example. Readers still see the complete Python source. Keep running the examples that produce static figures. The interactive notebook and animation already demonstrate the interface.

## Check

Use a disposable checkout, with the development dependencies, Pandoc and a working PySide6 installation. Point `checks` to an absolute path. The first command deliberately stops the offscreen example after five seconds. On macOS arm64 with Python 3.14.10 it showed the main thread waiting in `app.exec()`.

```sh
QT_QPA_PLATFORM=offscreen python -c 'import faulthandler, runpy; faulthandler.dump_traceback_later(5, exit=True); runpy.run_path("doc/plots/interactive.py")'
git apply "$checks/patches/iminuit/docs/interactive.patch"
FAST=1 QT_QPA_PLATFORM=offscreen python -m sphinx -W -D llms_txt_enabled=0 -b html doc "$out"
grep 'custom visualization' "$out/reference.html"
```

With this and the FAQ change the HTML build passed using Sphinx 9.2 and Pandoc 3.15. Notebook execution was disabled. With the optional Markdown export enabled, HTML also rendered but the exporter raised 40 unknown-node warnings under `-W`, none in the FAQ. No Qt code or documentation build settings change in this proposal.
