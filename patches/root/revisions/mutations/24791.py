H = "math/minuit2/src/MnHesse.cxx"
F = "math/minuit2/inc/Minuit2/FunctionMinimum.h"
CALL = "   min.AddKeepingStatus(st);\n"
KEEP = "Add(state, fPtr->fReachedCallLimit ? MnReachedCallLimit : fPtr->fAboveMaxEdm ? MnAboveMaxEdm : MnValid);"
MUTATIONS = [
    ("HESSE resets the status (master)", H, CALL, "   min.Add(st);\n"),
    ("HESSE sets the call limit flag when it runs out (as submitted)", H, CALL,
     "   FunctionMinimum::Status status = FunctionMinimum::MnValid;\n   if (min.HasReachedCallLimit() || st.Error().HasReachedCallLimit())\n      status = FunctionMinimum::MnReachedCallLimit;\n   else if (min.IsAboveMaxEdm())\n      status = FunctionMinimum::MnAboveMaxEdm;\n   min.Add(st, status);\n"),
    ("status from the public accessors (snippet of the review)", H, CALL,
     "   FunctionMinimum::Status status = FunctionMinimum::MnValid;\n   if (min.HasReachedCallLimit())\n      status = FunctionMinimum::MnReachedCallLimit;\n   else if (min.IsAboveMaxEdm())\n      status = FunctionMinimum::MnAboveMaxEdm;\n   min.Add(st, status);\n"),
    ("the same, but not if the EDM is NaN", H, CALL,
     "   FunctionMinimum::Status status = FunctionMinimum::MnValid;\n   if (min.HasReachedCallLimit())\n      status = FunctionMinimum::MnReachedCallLimit;\n   else if (min.IsAboveMaxEdm() && !(min.Edm() != min.Edm()))\n      status = FunctionMinimum::MnAboveMaxEdm;\n   min.Add(st, status);\n"),
    ("AddKeepingStatus drops the call limit", F, KEEP, "Add(state, fPtr->fAboveMaxEdm ? MnAboveMaxEdm : MnValid);"),
    ("AddKeepingStatus drops the EDM flag", F, KEEP, "Add(state, fPtr->fReachedCallLimit ? MnReachedCallLimit : MnValid);"),
    ("AddKeepingStatus uses IsAboveMaxEdm()", F, KEEP, "Add(state, fPtr->fReachedCallLimit ? MnReachedCallLimit : IsAboveMaxEdm() ? MnAboveMaxEdm : MnValid);"),
]
