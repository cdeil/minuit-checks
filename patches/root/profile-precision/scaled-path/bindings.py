"""Install the one- or two-coordinate experiment into a disposable standalone source tree."""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def install(source):
    entry = source / "MnMinos.cxx"
    header = source / "continuation.hxx"
    text = entry.read_text()
    line = "   MnCross aopt = cross(para, xmid, xdir, toler, maxcalls);"
    if text.count(line) != 1 or header.exists() or "ContinuationTrial::" in text:
        raise ValueError("Expected unmodified ROOT 5a24534344")
    change = (
        line
        + """
   if (auto result = ContinuationTrial::Recover(fFCN, fMinimum, aopt, par, direction, err, maxcalls))
      aopt = *result;"""
    )
    code = Path(__file__).with_name(header.name).read_text()
    key = 'std::getenv("MINUIT_CONTINUATION_MODE")'
    if code.count(key) != 1:
        raise ValueError("Unexpected continuation source")
    header.write_text(code.replace(key, '"scaled-stop"'))
    entry.write_text('#include "continuation.hxx"\n' + text.replace(line, change))


def install_contours(source, mode):
    if mode not in ("checked", "checked-refit"):
        raise ValueError(mode)
    here = Path(__file__).resolve().parent
    helpers = here / "contours"
    with tempfile.TemporaryDirectory(dir=source) as tmp:
        folder = Path(tmp)
        for name in ("MnContours", "MnFunctionCross"):
            shutil.copyfile(source / f"{name}.cxx", folder / f"{name}.pinned.cxx")
        shutil.copyfile(here / "trialmodule.cxx", folder / "trialmodule.pinned.cxx")
        shutil.copyfile(source / "continuation.hxx", folder / "continuation.hxx")
        subprocess.run(
            [sys.executable, "-B", helpers / "prepare.py"], cwd=folder, check=True
        )
        # Both translation units use the same search helpers.
        header = (folder / "continuation.hxx").read_text()
        for signature in (
            "double Dot(",
            "std::optional<Matrix> Cholesky(",
            "std::optional<MnCross> Recover(",
        ):
            assert header.count("\n" + signature) == 1
            header = header.replace("\n" + signature, "\ninline " + signature)
        (source / "continuation.hxx").write_text(header)
        key = 'std::getenv("MINUIT_CONTOUR_MODE")'
        contour = (helpers / "contour.hxx").read_text()
        assert contour.count(key) == 1
        (source / "contour.hxx").write_text(contour.replace(key, f'"{mode}"'))
        shutil.copyfile(helpers / "trace.hxx", source / "trace.hxx")
        # No MnFunctionCross instrumentation is needed in the bindings.
        (source / "MnContours.cxx").write_text(
            '#include "contour.hxx"\n' + (folder / "MnContours.trial.cxx").read_text()
        )


if __name__ == "__main__":
    target = Path(sys.argv[1]).resolve()
    install(target)
    if len(sys.argv) > 2 and sys.argv[2] != "scaled-path":
        install_contours(target, sys.argv[2].removeprefix("scaled-"))
