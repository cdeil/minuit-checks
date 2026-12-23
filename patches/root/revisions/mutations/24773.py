F = "math/minuit2/src/MnUserParameterState.cxx"
UP = "   if (par.HasUpperLimit() && !(value < par.UpperLimit()))\n      return par.UpperLimit() - 0.1 * par.Error();\n"
LO = "   if (par.HasLowerLimit() && !(value > par.LowerLimit()))\n      return par.LowerLimit() + 0.1 * par.Error();\n"
CALL = "fIntParameters[IntOfExt(e)] = Ext2int(e, StartValueInsideLimits(Parameter(e)));"
MUTATIONS = [
    ("upper: on the limit counts as inside", F, "!(value < par.UpperLimit())", "!(value <= par.UpperLimit())"),
    ("lower: on the limit counts as inside", F, "!(value > par.LowerLimit())", "!(value >= par.LowerLimit())"),
    ("upper: NaN is not replaced", F, "!(value < par.UpperLimit())", "value >= par.UpperLimit()"),
    ("lower: NaN is not replaced", F, "!(value > par.LowerLimit())", "value <= par.LowerLimit()"),
    ("drop the upper branch", F, UP, ""),
    ("drop the lower branch", F, LO, ""),
    ("lower branch first", F, UP + LO, LO + UP),
    ("upper: 10% becomes 20%", F, "par.UpperLimit() - 0.1 * par.Error()", "par.UpperLimit() - 0.2 * par.Error()"),
    ("lower: 10% becomes 20%", F, "par.LowerLimit() + 0.1 * par.Error()", "par.LowerLimit() + 0.2 * par.Error()"),
    ("upper check ignores HasUpperLimit", F, "if (par.HasUpperLimit() && !(value < par.UpperLimit()))", "if (!(value < par.UpperLimit()))"),
    ("lower check ignores HasLowerLimit", F, "if (par.HasLowerLimit() && !(value > par.LowerLimit()))", "if (!(value > par.LowerLimit()))"),
    ("SetLimits uses the internal value", F, "   fParameters.SetLimits(e, low, up);\n   fCovarianceValid = false;\n   // Start from the external value. The internal value belongs to the\n   // previous transformation if the parameter already had limits.\n   if (!Parameter(e).IsFixed() && !Parameter(e).IsConst())\n      " + CALL,
     "   fParameters.SetLimits(e, low, up);\n   fCovarianceValid = false;\n   if (!Parameter(e).IsFixed() && !Parameter(e).IsConst())\n      fIntParameters[IntOfExt(e)] = Ext2int(e, fIntParameters[IntOfExt(e)]);"),
    ("SetUpperLimit uses the internal value", F, "   fParameters.SetUpperLimit(e, up);\n   fCovarianceValid = false;\n   if (!Parameter(e).IsFixed() && !Parameter(e).IsConst())\n      " + CALL,
     "   fParameters.SetUpperLimit(e, up);\n   fCovarianceValid = false;\n   if (!Parameter(e).IsFixed() && !Parameter(e).IsConst())\n      fIntParameters[IntOfExt(e)] = Ext2int(e, fIntParameters[IntOfExt(e)]);"),
    ("SetLowerLimit uses the internal value", F, "   fParameters.SetLowerLimit(e, low);\n   fCovarianceValid = false;\n   if (!Parameter(e).IsFixed() && !Parameter(e).IsConst())\n      " + CALL,
     "   fParameters.SetLowerLimit(e, low);\n   fCovarianceValid = false;\n   if (!Parameter(e).IsFixed() && !Parameter(e).IsConst())\n      fIntParameters[IntOfExt(e)] = Ext2int(e, fIntParameters[IntOfExt(e)]);"),
]
