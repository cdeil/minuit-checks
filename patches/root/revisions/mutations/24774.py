S = "math/minuit2/src/MnUserParameterState.cxx"
M = "math/minuit2/src/Minuit2Minimizer.cxx"
KEEP = '''   // Keep the precision set by the user. Only now: the loop above recomputes the internal values of the
   // parameters with limits, and with a coarse precision that would move a value at a limit away from it.
   fParameters.SetPrecision(trafo.Precision().Eps());

'''
LOOP = "   for (auto const &ipar : trafo.Parameters()) {\n      if (ipar.IsConst()) {\n         Add(ipar.GetName(), ipar.Value());\n      } else if (ipar.IsFixed()) {\n         Add(ipar.GetName(), ipar.Value(), ipar.Error());\n         if (ipar.HasLimits()) {"
MUTATIONS = [
    ("state: precision is not kept", S, KEEP, ""),
    ("state: precision is set before the limits", S, LOOP, "   fParameters.SetPrecision(trafo.Precision().Eps());\n" + LOOP),
    ("minimizer: a value <= 0 does not reset", M, "state.SetPrecision(precision > 0 ? precision : MnMachinePrecision().Eps());", "if (precision > 0)\n      state.SetPrecision(precision);"),
    ("minimizer: Minimize() does not set the precision", M, "   SetStatePrecision(fState, Precision());\n\n   // add extra options if needed", "\n   // add extra options if needed"),
]
