# Mutations of the lines that the EDM goal adds: mutate.py <build> 'Minuit2.Hesse*' mutations.py
H = "math/minuit2/src/MnHesse.cxx"
F = "math/minuit2/inc/Minuit2/FunctionMinimum.h"
V = "math/minuit2/src/VariableMetricBuilder.cxx"
COND = "   if (min.EdmGoal() > 0 && st.Error().IsValid() && !min.HasReachedCallLimit()) {\n"
JUDGE = "      min.Add(st, st.Edm() > 10 * min.EdmGoal() ? FunctionMinimum::MnAboveMaxEdm : FunctionMinimum::MnValid);\n"
SET1 = "   FunctionMinimum min(seed, fcn.Up());\n   // store the goal, so that MnHesse can judge the EDM of a later call with the rule used below\n   min.SetEdmGoal(edmval);\n"
SET2 = "      min = Minimum(fcn, gc, seed, result, maxfcn_eff, edmval);\n      min.SetEdmGoal(edmval);\n"
MUTATIONS = [
    ("HESSE never judges the EDM (base branch)", H, COND, "   if (false) {\n"),
    ("HESSE judges also without a goal", H, COND, "   if (st.Error().IsValid() && !min.HasReachedCallLimit()) {\n"),
    ("HESSE judges also if it failed and has no new EDM", H, COND, "   if (min.EdmGoal() > 0 && !min.HasReachedCallLimit()) {\n"),
    ("HESSE judges also a minimum at the call limit", H, COND, "   if (min.EdmGoal() > 0 && st.Error().IsValid()) {\n"),
    ("condition on the goal inverted", H, COND, "   if (!(min.EdmGoal() > 0) && st.Error().IsValid() && !min.HasReachedCallLimit()) {\n"),
    ("maximum EDM is the goal, not 10 times the goal", H, JUDGE, JUDGE.replace("10 * min.EdmGoal()", "min.EdmGoal()")),
    ("maximum EDM is 100 times the goal", H, JUDGE, JUDGE.replace("10 * min.EdmGoal()", "100 * min.EdmGoal()")),
    ("comparison inverted", H, JUDGE, JUDGE.replace("st.Edm() > 10", "st.Edm() < 10")),
    ("judged minimum is always valid (master)", H, JUDGE, "      min.Add(st);\n"),
    ("judged minimum is always above the maximum EDM", H, JUDGE, "      min.Add(st, FunctionMinimum::MnAboveMaxEdm);\n"),
    ("the judged state is added a second time with the old status", H, JUDGE + "      return;\n", JUDGE),
    ("MIGRAD does not store the goal before iterating", V, SET1, "   FunctionMinimum min(seed, fcn.Up());\n"),
    ("MIGRAD does not store the goal after iterating", V, SET2, "      min = Minimum(fcn, gc, seed, result, maxfcn_eff, edmval);\n"),
    ("MIGRAD stores the maximum EDM as goal", V, SET2, SET2.replace("SetEdmGoal(edmval)", "SetEdmGoal(10 * edmval)")),
    ("MIGRAD stores the goal before its factor 0.002", V, SET1, SET1.replace("SetEdmGoal(edmval)", "SetEdmGoal(edmval / 0.002)")),
    ("a new minimum has a goal of 1", F, "double fEdmGoal = 0.;", "double fEdmGoal = 1.;"),
    ("SetEdmGoal stores nothing", F, "void SetEdmGoal(double goal) { fPtr->fEdmGoal = goal; }", "void SetEdmGoal(double) {}"),
    ("EdmGoal returns 0", F, "double EdmGoal() const { return fPtr->fEdmGoal; }", "double EdmGoal() const { return 0.; }"),
]
