"""Add optional no-callback checks at the four observed contour extrema."""

import sys
from pathlib import Path


def generate(src, dst, replacements):
    text = src.read_text()
    for before, after in replacements:
        assert text.count(before) == 1, (src, before)
        text = text.replace(before, after)
    dst.write_text(text)


root, binding = map(Path, sys.argv[1:3])
out = Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
generate(
    root / "src/MnContours.cxx",
    out / "contours.cxx",
    [
        (
            '#include "Minuit2/MnContours.h"',
            '#include "Minuit2/MnContours.h"\n#include "evidence.hxx"',
        ),
        (
            "   // start from minimizing in p1 and fixing p0 to lower Minos value",
            """   AxisStudy::evidence.count = 0;
   const auto accepted = [&](const FunctionMinimum &minimum, unsigned fixed, unsigned other,
                             int direction, bool atLimit) {
      return AxisStudy::evidence.Observe({fixed, direction, atLimit, minimum.IsValid(),
             minimum.UserState().Value(fixed), minimum.UserState().Value(other),
             (minimum.Fval() - fMinimum.Fval()) / fFCN.Up()});
   };

   // start from minimizing in p1 and fixing p0 to lower Minos value""",
        ),
        (
            "if (!exy_lo.IsValid())",
            "if (!accepted(exy_lo, px, py, -1, mnex.AtLowerLimit()))",
        ),
        (
            "if (!exy_up.IsValid())",
            "if (!accepted(exy_up, px, py, 1, mnex.AtUpperLimit()))",
        ),
        (
            "if (!eyx_lo.IsValid())",
            "if (!accepted(eyx_lo, py, px, -1, mney.AtLowerLimit()))",
        ),
        (
            "if (!eyx_up.IsValid())",
            "if (!accepted(eyx_up, py, px, 1, mney.AtUpperLimit()))",
        ),
    ],
)

generate(
    binding,
    out / "binding.cxx",
    [
        (
            "#include <Python.h>",
            '#include <Python.h>\n#include "evidence.hxx"\n#include <cstdlib>',
        ),
        (
            "      Callback f(fcn, gradient, up);",
            """      AxisStudy::evidence.count = 0;
      const auto cut = std::getenv("AXIS_THRESHOLD");
      AxisStudy::evidence.threshold = cut ? std::atof(cut) : 0.;
      AxisStudy::evidence.includeLimits = std::getenv("AXIS_INCLUDE_LIMITS") != nullptr;
      Callback f(fcn, gradient, up);""",
        ),
        (
            '      return Check(Py_BuildValue("(NNNN)", parentRow.release(), sides.release(), vertices.release(),\n                                 contourCalls.release())).release();',
            """      auto axis = Check(PyList_New(0));
      for (unsigned i = 0; i < AxisStudy::evidence.count; ++i) {
         const auto &row = AxisStudy::evidence.axis[i];
         auto record = Check(Py_BuildValue("(Iiiiddd)", row.parameter, row.direction, row.atLimit,
                                          row.valid, row.fixedCoordinate, row.otherCoordinate, row.rise));
         if (PyList_Append(axis.get(), record.get()) < 0)
            throw PythonError{};
      }
      return Check(Py_BuildValue("(NNNNN)", parentRow.release(), sides.release(), vertices.release(),
                                 contourCalls.release(), axis.release())).release();""",
        ),
    ],
)
