S = "math/minuit2/src/MnFunctionCross.cxx"
START = "const bool hasAccurateStart = fState.CovarianceStatus() == 3;"
RULE = """(hasAccurateStart && min.State().IsValid() && min.Edm() < tlf &&
                               min.Edm() < std::fabs(prec.Eps2() * min.Fval()));"""
LIMIT = "min.Edm() < std::fabs(prec.Eps2() * min.Fval())"
MUTATIONS = [
    ("only a valid minimum, as before", S, RULE, "false;"),
    ("no bound by the tolerance on the function", S, RULE, f"(hasAccurateStart && min.State().IsValid() && {LIMIT});"),
    ("bound of ten times the tolerance", S, RULE, f"(hasAccurateStart && min.State().IsValid() && min.Edm() < 10 * tlf && {LIMIT});"),
    ("bound of a tenth of the tolerance", S, RULE, f"(hasAccurateStart && min.State().IsValid() && min.Edm() < 0.1 * tlf && {LIMIT});"),
    ("one of the two bounds is enough", S, RULE, f"(hasAccurateStart && min.State().IsValid() && (min.Edm() < tlf || {LIMIT}));"),
    ("machine limit with Eps in place of Eps2", S, RULE,
     "(hasAccurateStart && min.State().IsValid() && min.Edm() < tlf && min.Edm() < std::fabs(prec.Eps() * min.Fval()));"),
    ("no bound by the machine limit", S, RULE, "(hasAccurateStart && min.State().IsValid() && min.Edm() < tlf);"),
    ("no check of the state", S, RULE, f"(hasAccurateStart && min.Edm() < tlf && {LIMIT});"),
    ("from any covariance", S, START, "const bool hasAccurateStart = true;"),
    ("from an approximate covariance too", S, START, "const bool hasAccurateStart = fState.CovarianceStatus() >= 1;"),
    ("from a covariance that was made positive definite too", S, START, "const bool hasAccurateStart = fState.CovarianceStatus() >= 2;"),
    ("from a covariance that is not accurate only", S, START, "const bool hasAccurateStart = fState.CovarianceStatus() != 3;"),
    ("first minimization as before", S, "\n   if (!isUsable(min0))", "\n   if (!min0.IsValid())"),
    ("second minimization as before", S, "\n   if (!isUsable(min1)) {", "\n   if (!min1.IsValid()) {"),
    ("minimizations while the slope is negative as before", S, "\n         if (!isUsable(min1)) {", "\n         if (!min1.IsValid()) {"),
    ("third minimization as before", S, "\n   if (!isUsable(min2)) {", "\n   if (!min2.IsValid()) {"),
    ("further minimizations as before", S, "\n      if (!isUsable(min2)) {", "\n      if (!min2.IsValid()) {"),
]
