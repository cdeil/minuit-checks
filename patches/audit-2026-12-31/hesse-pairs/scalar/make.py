import os
from pathlib import Path

src = (
    Path(os.environ["MINUIT_BASE"]) / "base/math/minuit2/src/MnHesse.cxx"
).read_text()
needle = "\n         // see if converged\n"
assert src.count(needle) == 1
same = "std::fabs(g2(i) - g2bfor) <= 8. * prec.Eps() * std::fabs(g2(i))"
for name, pred, action in [
    ("compare", "icyc == 0 && " + same, "d = std::clamp(d, 0.1 * dlast, 10. * dlast);"),
    ("shrink", "icyc == 0 && " + same, "d = std::max(dmin, 0.1 * dlast);"),
    (
        "shrinklarge",
        same + " && sag > 32. * prec.Eps2() * (std::abs(amin)+mfcn.Up())",
        "d = std::max(dmin, 0.1 * dlast);",
    ),
    (
        "adapt",
        "sag > 8. * prec.Eps2() * (std::abs(amin)+mfcn.Up()) && dlast > 1.01 * dmin",
        "d = std::max(dmin, 0.2 * dlast);",
    ),
    (
        "mild",
        "sag > 0.01 * mfcn.Up() && sag > 128. * prec.Eps() * (std::abs(amin)+mfcn.Up()) && dlast > 1.01 * dmin",
        "d = std::max(dmin, 0.25 * dlast);",
    ),
]:
    block = f"""         if ({pred}) {{
            {action}
            continue;
         }}

"""
    Path(name + ".cxx").write_text(src.replace(needle, "\n" + block + needle))
