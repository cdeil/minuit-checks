"""Add optional stage logging and the candidate contour experiment to pinned sources."""

import re
from pathlib import Path


def once(source, old, new):
    assert source.count(old) == 1, old
    return source.replace(old, new)


continuation = Path("continuation.hxx").read_text()
Path("continuation.hxx").write_text(
    once(continuation, "   const unsigned limit;", "   unsigned limit;")
)

contour = Path("MnContours.pinned.cxx").read_text()
stages = (
    "minos-x",
    "minos-y",
    "axial-xlo",
    "border-xlo",
    "axial-xhi",
    "border-xhi",
    "axial-ylo",
    "border-ylo",
    "axial-yhi",
    "border-yhi",
    "budget",
    "insert",
    "complete",
)
occurrence = re.compile(r"( +)return ContoursError\(")
it = iter(stages)
contour = occurrence.sub(
    lambda match: (
        f'{match[1]}ContourTrial::Trace("{next(it)}", result.size(), nfcn);\n'
        f"{match[1]}return ContoursError("
    ),
    contour,
)
assert next(it, None) is None
for name in ("exy_lo", "exy_up", "eyx_lo", "eyx_up"):
    signature = f"   if (!{name}.IsValid()) {{"
    contour = once(
        contour,
        signature,
        signature
        + f'\n      ContourTrial::TraceMinimum("{name}", {name}, fMinimum.Fval() + fFCN.Up());',
    )
signature = "         if (!opt.IsValid() || opt.AtLimit()) {"
contour = once(
    contour,
    signature,
    signature + '\n            ContourTrial::TraceCross("insertion", opt, i);',
)
for name in ("mnex", "mney"):
    signature = f"   if (!{name}.IsValid()) {{"
    contour = once(
        contour, signature, signature + f"\n      ContourTrial::TraceMinos({name});"
    )
contour = once(
    contour,
    "   result.reserve(npoints);",
    """   result.reserve(npoints);
   ContourTrial::Recovery recovery(fFCN, fMinimum, px, py, npoints, maxcalls);
   std::vector<std::pair<double, double>> partialBeforeRepair;
   auto tryRadial = [&] {
      if (recovery.CanRadial() && nfcn < maxcalls) {
         recovery.SetBudget(maxcalls - nfcn);
         auto radial = recovery.Radial(npoints);
         nfcn += recovery.NewCalls();
         if (!radial.empty())
            result = std::move(radial);
      }
   };""",
)
for obj, first, second, side, change, offset in (
    ("exy_lo", "px", "py", "Lower", "yvalues_xlo", "valx + ex.first"),
    ("exy_up", "px", "py", "Upper", "yvalues_xup", "valx + ex.second"),
    ("eyx_lo", "py", "px", "Lower", "xvalues_ylo", "valy + ey.first"),
    ("eyx_up", "py", "px", "Upper", "xvalues_yup", "valy + ey.second"),
):
    error = "mnex" if first == "px" else "mney"
    app = "migrad0" if first == "px" else "migrad1"
    initial = f"   FunctionMinimum {obj} = {app}();\n   nfcn += {obj}.NFcn();"
    contour = once(
        contour,
        initial,
        f"""   std::optional<ContourTrial::Spot> trial_{obj};
   auto repair_{obj} = [&] {{
      recovery.SetBudget(maxcalls - nfcn);
      trial_{obj} = recovery.AxisPoint({first}, {offset}, {error}.{side}State().Params());
      nfcn += recovery.NewCalls();
   }};
   const bool can_{obj} = recovery.CanAxis() && !{error}.At{side}Limit();
   if (can_{obj} && recovery.Prefer() && nfcn < maxcalls)
      repair_{obj}();
   bool skipped_{obj} = bool(trial_{obj});
   FunctionMinimum {obj} = skipped_{obj} ? fMinimum : {app}();
   if (!skipped_{obj})
      nfcn += {obj}.NFcn();""",
    )
    hook = f"   if (!{obj}.IsValid()) {{"
    contour = once(
        contour,
        hook,
        f"""   if (!{obj}.IsValid() && !{obj}.HasReachedCallLimit() &&
       std::isfinite({obj}.Fval()) && {obj}.Fval() >= fMinimum.Fval() - 0.01 * fFCN.Up() &&
       can_{obj} && !recovery.Prefer() && nfcn < maxcalls)
      repair_{obj}();
   if (!{obj}.IsValid() && !trial_{obj}) {{""",
    )
    value = f"{obj}.UserState().Value({second})"
    contour = once(
        contour,
        f"{change}[0] = {value};",
        f"{change}[0] = trial_{obj} ? trial_{obj}->coordinates[{second}] : {value};",
    )
    idx = contour.index(
        '      ContourTrial::Trace("axial-',
        contour.index(f"if (!{obj}.IsValid() && !trial_{obj})"),
    )
    contour = (
        contour[:idx]
        + f"""      if (!{obj}.HasReachedCallLimit() &&
          {obj}.Fval() >= fMinimum.Fval() - 0.01 * fFCN.Up())
         tryRadial();
"""
        + contour[idx:]
    )
    indx = contour.index(f"   {change}[0] =")
    indx = contour.index("\n", indx)
    plotting = (
        "{" + f"{offset}, {change}[0]" + "}"
        if first == "px"
        else "{" + f"{change}[0], {offset}" + "}"
    )
    xy = plotting[1:-1]
    contour = (
        contour[:indx]
        + f"""
   const double value_{obj} = trial_{obj} ? trial_{obj}->value : {obj}.Fval();
   ContourTrial::TraceVertex("{obj}", {xy}, value_{obj}, fMinimum.Fval(), fFCN.Up());
   if (recovery.Enabled())
      recovery.Remember({plotting}, trial_{obj} ? trial_{obj}->coordinates : {obj}.UserState().Params(), bool(trial_{obj}));"""
        + contour[indx:]
    )


for name in ("mnex", "mney"):
    signature = f"      ContourTrial::TraceMinos({name});"
    contour = once(
        contour,
        signature,
        signature
        + f"""
      if (!{name}.LowerNewMin() && !{name}.UpperNewMin() &&
          !{name}.AtLowerMaxFcn() && !{name}.AtUpperMaxFcn())
         tryRadial();""",
    )

signature = """         MnCross opt = cross(par, pmid, pdir, toler, maxcalls);
         nfcn += opt.NFcn();
         if (!opt.IsValid() || opt.AtLimit()) {"""
contour = once(
    contour,
    signature,
    """         std::optional<ContourTrial::Sample> trial_insert;
         auto repairInsert = [&] {
            if (recovery.Checked() && !recovery.Used())
               partialBeforeRepair = result;
            recovery.SetBudget(maxcalls - nfcn);
            const ContourTrial::Pair first{idist1->first, idist1->second};
            const ContourTrial::Pair second{idist2->first, idist2->second};
            for (const double weight : {0.5, 0.75, 0.25}) {
               const ContourTrial::Pair middle{weight * first[0] + (1. - weight) * second[0],
                                               weight * first[1] + (1. - weight) * second[1]};
               trial_insert = recovery.Insert(first, second, middle, {xdircr, ydircr}, weight);
               if (trial_insert) {
                  xmidcr = middle[0];
                  ymidcr = middle[1];
                  break;
               }
            }
            nfcn += recovery.NewCalls();
         };
         if (recovery.Prefer() && a1 == 0.5 && nfcn < maxcalls)
            repairInsert();
         MnCross opt = trial_insert ? MnCross{} : cross(par, pmid, pdir, toler, maxcalls);
         nfcn += opt.NFcn();
         if (!trial_insert && !opt.IsValid() && !opt.AtMaxFcn() && !opt.NewMinimum() && !opt.AtLimit() &&
             recovery.CanInsert() && (a1 < 0.3 || recovery.Fast()) && !recovery.Prefer() && nfcn < maxcalls)
            repairInsert();
         if ((!opt.IsValid() || opt.AtLimit()) && !trial_insert) {""",
)
contour = once(
    contour,
    '               ContourTrial::Trace("insert", result.size(), nfcn);',
    "               if (!opt.NewMinimum() && !opt.AtMaxFcn()) tryRadial();\n"
    '               ContourTrial::Trace("insert", result.size(), nfcn);',
)
contour = once(
    contour,
    "            double aopt = opt.Value();",
    "            double aopt = trial_insert ? trial_insert->t : opt.Value();",
)
signature = '            print.Info("Found new point - pos:'
idx = contour.index(signature)
contour = (
    contour[:idx]
    + """            const double level = trial_insert ? trial_insert->spot.value : opt.State().Fval();
            ContourTrial::TraceVertex(trial_insert ? "corrector" : "legacy", result[pos].first, result[pos].second,
                                      level, fMinimum.Fval(), fFCN.Up());
            if (recovery.Enabled())
               recovery.Remember({result[pos].first, result[pos].second},
                                 trial_insert ? trial_insert->spot.coordinates : opt.State().Params(),
                                 bool(trial_insert));
"""
    + contour[idx:]
)
signature = '   ContourTrial::Trace("complete", result.size(), nfcn);'
contour = once(
    contour,
    signature,
    """   if (recovery.Checked() && recovery.Used()) {
      if (nfcn >= maxcalls)
         result = std::move(partialBeforeRepair);
      else {
         recovery.SetBudget(maxcalls - nfcn);
         const bool accepted = recovery.Check(result);
         nfcn += recovery.NewCalls();
         if (!accepted) {
            result = std::move(partialBeforeRepair);
            tryRadial();
         }
      }
   }
   ContourTrial::Trace("complete", result.size(), nfcn);""",
)
contour = once(
    contour, 'result[pos], "fcn = ",opt.State().Fval()', 'result[pos], "fcn = ", level'
)
Path("MnContours.trial.cxx").write_text(contour)

cross = Path("MnFunctionCross.pinned.cxx").read_text()
pattern = re.compile(r"( +if \(!min[01].IsValid\(\)\)[ \t]*\{?)\n")
count = [0]


def trace_cross(match):
    line = match[1]
    variable = re.search(r"min[01]", line)[0]
    count[0] += 1
    return f'{line}\n      ContourTrial::TraceMinimum("cross-{count[0]}", {variable}, aim);\n'


cross = pattern.sub(trace_cross, cross)
cross = once(
    cross,
    '   if (!min0.IsValid())\n      ContourTrial::TraceMinimum("cross-1", min0, aim);\n      return MnCross(fState, nfcn);',
    '   if (!min0.IsValid()) {\n      ContourTrial::TraceMinimum("cross-1", min0, aim);\n      return MnCross(fState, nfcn);\n   }',
)
Path("MnFunctionCross.trial.cxx").write_text(cross)
module = Path("trialmodule.pinned.cxx").read_text()
module = once(
    module,
    "   unsigned strategy = 1;",
    "   unsigned strategy = 1;\n   unsigned npoints = 8;",
)
module = once(module, "OOOOOddOO|IpOd", "OOOOOddOO|IpOdI")
module = once(module, "&reference, &contourUp))", "&reference, &contourUp, &npoints))")
module = once(module, "unsigned(indices[1]), 8);", "unsigned(indices[1]), npoints);")
Path("trialmodule.cxx").write_text(module)
