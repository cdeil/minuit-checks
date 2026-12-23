S = "math/minuit2/src/MnUserParameterState.cxx"
M = "math/minuit2/src/Minuit2Minimizer.cxx"
KEEP = '''   // Keep the precision set by the user. Only now: the loop above recomputes the internal values of the
   // parameters with limits, and with a coarse precision that would move a value at a limit away from it.
   fParameters.SetPrecision(trafo.Precision().Eps());

'''
LOOP = "   for (auto const &ipar : trafo.Parameters()) {\n"
SET = "      if (precision > 0)\n         fState.SetPrecision(precision);\n"
RESET = "   ~PrecisionGuard() { fState.SetPrecision(MnMachinePrecision().Eps()); }"
SITE = "   const PrecisionGuard precisionGuard(fState, Precision());\n\n"
AFTER = {
    "Minimize": "   // add extra options if needed",
    "Minos": "   ROOT::Minuit2::MnMinos minos(*fMinuitFCN, *fMinimum);",
    "Scan": "   MnParameterScan scan(*fMinuitFCN, fState.Parameters());",
    "Contour": "   // eventually one should specify tolerance in contours",
    "Hesse": "   ROOT::Minuit2::MnHesse hesse(customizedStrategy(Strategy(), fOptions));",
}
MUTATIONS = [
    ("state: precision is not kept", S, KEEP, ""),
    ("state: precision is set before the limits", S, LOOP, "   fParameters.SetPrecision(trafo.Precision().Eps());\n" + LOOP),
    ("minimizer: the option is not passed on", M, SET, ""),
    ("minimizer: a value <= 0 is passed on", M, SET, "      fState.SetPrecision(precision);\n"),
    ("minimizer: the default is not set again after the call", M, RESET, "   ~PrecisionGuard() {}"),
    ("minimizer: as pushed before (set at the start, also for <= 0, no reset after the call)", M, SET + "   }\n" + RESET,
     "      fState.SetPrecision(precision > 0 ? precision : MnMachinePrecision().Eps());\n   }\n   ~PrecisionGuard() {}"),
] + [(f"minimizer: {name} does not use the option", M, SITE + after, after) for name, after in AFTER.items()]
