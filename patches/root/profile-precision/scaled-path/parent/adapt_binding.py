"""Insert an explicit parent experiment into the standalone research binding."""

import sys
from pathlib import Path

source = Path(sys.argv[1]).read_text()


def replace(old, new):
    global source
    assert source.count(old) == 1, old
    source = source.replace(old, new)


# inserted optional also explicitly
replace("#include <memory>", "#include <memory>\n#include <optional>")
replace(
    '#include "Minuit2/MnContours.h"',
    '''#include "Minuit2/MnContours.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMatrix.h"''',
)
replace("struct Counter {", Path("parent.hxx").read_text() + "\nstruct Counter {")
replace(
    "   int retryParent = 0;",
    """   int retryParent = 0;
   unsigned polishBudget = 0;
   const char *polishMethod = "none";
   PyObject *search = Py_None;""",
)
replace('"OOOOOddOO|IpOd"', '"OOOOOddOO|IpOdsIO"')
replace(
    "&reference, &contourUp))",
    "&reference, &contourUp,\n                         &polishMethod, &polishBudget, &search))",
)
replace(
    "      const auto &parent = fit.UserState();",
    """
      const auto original = Describe(fit);
      const auto beforePolish = f.fCalls;
      const auto refined = Refine(f, fit, polishMethod, polishBudget, search);
      auto diagnostic = Check(Py_BuildValue("(ssNIINNN)", polishMethod, refined.reason.c_str(),
         original.release(), f.fCalls - beforePolish, polishBudget,
         refined.candidate ? Describe(*refined.candidate).release() : Check(Py_NewRef(Py_None)).release(),
         refined.beforeHesse ? Describe(*refined.beforeHesse).release() : Check(Py_NewRef(Py_None)).release(),
         refined.search ? Py_NewRef(refined.search.get()) : Py_NewRef(Py_None)));
      if (refined.reason == "adopted")
         fit = *refined.candidate;
      parentFunctionCalls += f.fCalls - beforePolish;
      const auto &parent = fit.UserState();""".replace(
        "const auto original", "auto original"
    ),
)
replace(
    'Py_BuildValue("(NNNN)", parentRow.release(), sides.release(), vertices.release(),\n                                 contourCalls.release())',
    'Py_BuildValue("(NNNNN)", parentRow.release(), sides.release(), vertices.release(),\n                                 contourCalls.release(), diagnostic.release())',
)
replace('"_trial", nullptr', '"_polish", nullptr')
replace("PyInit__trial(void)", "PyInit__polish(void)")
Path("polishmodule.cxx").write_text(source)
