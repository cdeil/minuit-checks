"""Classify every warning and error that Minuit2 logs: does the caller also get it as data?

python3 inventory.py ROOT_SOURCE > inventory.tsv

The program finds the calls in the source and stops if one is missing below or has moved.
Reference: ROOT 5a24534344.
"""

import re
import sys
from collections import Counter
from pathlib import Path

CALL = re.compile(r'^\s*print\.(Warn|Error)\s*\(\s*("(?:[^"\\]|\\.)*"|\w+)', re.M)

# file: {lines: (data, importance, condition, where the caller finds it)}
# data: yes = complete, part = the caller sees that something is wrong but not what, no = only the message
# importance: important = changes how the result has to be read, info = good to know, noise
SITES = {
    "FumiliFCNAdapter.h": {
        "76": ("no", "info", "number of parameters does not fit, followed by an assertion", ""),
        "141": ("no", "info", "fit method not supported by FUMILI", ""),
    },
    "MinimumError.h": {
        "67": ("part", "info", "inverse of the covariance is replaced by a diagonal matrix", "only the overload with ifail"),
    },
    "AnalyticalGradientCalculator.cxx": {
        "47 145": ("no", "info", "second derivatives of the user cannot be used", ""),
    },
    "BFGSErrorUpdator.cxx": {"96 101 106": ("no", "noise", "one covariance update is unusual or skipped", "")},
    "CombinedMinimumBuilder.cxx": {
        "30": ("no", "info", "MIGRAD failed, SIMPLEX and a second MIGRAD follow", ""),
        "35": ("yes", "", "MIGRAD and SIMPLEX failed", "FunctionMinimum::IsValid and the flags"),
        "44": ("part", "info", "the result is the one of SIMPLEX", "no covariance, but not why"),
    },
    "DavidonErrorUpdator.cxx": {"39 55 76": ("no", "noise", "one covariance update is unusual or skipped", "")},
    "FumiliBuilder.cxx": {
        "44": ("yes", "", "no free parameters", "MnUserParameterState::VariableParameters"),
        "56": ("part", "important", "negative EDM of the seed, which is returned as a valid minimum", "Edm() < 0"),
        "87 508 522": ("yes", "", "not converged", "IsAboveMaxEdm, HasReachedCallLimit"),
        "126": ("part", "important", "EDM does not improve after HESSE, the minimum is marked as valid", "Edm(), but not the goal"),
        "253 260 386 465": ("no", "noise", "the direction of one step was repaired", ""),
        "515": ("no", "important", "EDM above the goal, accepted because of the machine precision", ""),
    },
    "FumiliErrorUpdator.cxx": {"80": ("yes", "", "inversion failed", "MinimumError::InvertFailed")},
    "FumiliMinimizer.cxx": {"56": ("part", "info", "wrong type of FCN", "an empty result that is not valid")},
    "GradientCalculator.cxx": {"26": ("yes", "", "built without OpenMP", "returns false")},
    "Minuit2Minimizer.cxx": {
        "178 363": ("yes", "", "wrong index of a variable", "returns false"),
        "352": ("no", "info", "wrong index of a variable", "returns false, which also means: not fixed"),
        "404 414": ("part", "info", "function without the interface for FUMILI", "Minimize() returns false later"),
        "491 1134 1139 1190 1195 1254 915 920": ("yes", "", "called in the wrong order or without a valid minimum", "returns false"),
        "681 689": ("yes", "", "the minimum has a defect", "Status(), IsValidError, CovMatrixStatus"),
        "1068 1071": ("yes", "", "MINOS failed on one side", "MinosStatus() bits 1 and 2"),
        "1075 1078": ("part", "info", "MINOS stopped at a limit", "MinosStatus() bit 16, not which side"),
        "1161": ("yes", "", "scan has a wrong number of points", "returns false"),
        "1225": ("part", "important", "incomplete contour, the points found so far are dropped", "returns false, no reason and no points"),
        "1329 1330": ("yes", "", "HESSE failed", "returns false, Status(), CovMatrixStatus"),
    },
    "MnContours.cxx": {
        "69 79": ("yes", "", "MINOS failed for one of the two parameters", "ContoursError::XMinosError, YMinosError"),
        "156 165 177 186 200 209 220 229": ("part", "important", "no contour point at one end", "fewer points, no reason"),
        "307": ("part", "important", "call limit", "fewer points, no reason"),
    },
    "MnCovarianceSqueeze.cxx": {
        "39 54 78 82": ("no", "info", "the covariance of the remaining parameters is replaced by a diagonal matrix", ""),
    },
    "MnFunctionCross.cxx": {
        "113": ("yes", "", "lower minimum found", "MnCross::NewMinimum"),
        "400": ("no", "info", "both roots of the parabola have the same slope", ""),
    },
    "MnGlobalCorrelationCoeff.cxx": {"27": ("yes", "", "inversion failed", "IsValid")},
    "MnHesse.cxx": {
        "129 151 310 410": ("yes", "", "HESSE failed", "MinimumError::HesseFailed, InvertFailed, HasReachedCallLimit"),
        "220": ("no", "noise", "always printed for an analytical gradient, also if it is right", ""),
        "270": ("part", "important", "second derivative is zero", "HesseFailed, but not for which parameter"),
    },
    "MnLineSearch.cxx": {"394 612": ("no", "noise", "not compiled by default", "")},
    "MnMinos.cxx": {
        "30 42": ("no", "noise", "the error definition was changed, which is supported", ""),
        "189 191 194 199": ("yes", "", "call limit, new minimum or parameter limit", "MinosError::AtLowerMaxFcn, LowerNewMin, AtLowerLimit, ..."),
        "196 201": ("part", "important", "no crossing found", "LowerValid, UpperValid, but not why if none of the flags is set"),
    },
    "MnPosDef.cxx": {
        "104 115": ("no", "important", "diagonal of the matrix shifted, HESSE then calls the covariance accurate", ""),
        "157": ("yes", "", "matrix forced to be positive definite", "MinimumError::IsMadePosDef or IsNotPosDef"),
    },
    "MnSeedGenerator.cxx": {
        "172 223": ("no", "important", "no second derivatives for the seed, the fit goes on with zeros", ""),
        "270 277": ("no", "noise", "not compiled (#if 0)", ""),
    },
    "MnUserParameterState.cxx": {
        "185": ("no", "info", "the Hessian is replaced by a diagonal matrix", ""),
        "238 261": ("no", "info", "a constant parameter gets the new value, but not the new error and limits", ""),
    },
    "ModularFunctionMinimizer.cxx": {"106": ("yes", "", "call limit reached by the seed", "HasReachedCallLimit")},
    "NegativeG2LineSearch.cxx": {"57 107": ("no", "info", "second derivatives of the user cannot be used", "")},
    "SimplexBuilder.cxx": {"230 235": ("yes", "", "not converged", "HasReachedCallLimit, IsAboveMaxEdm")},
    "VariableMetricBuilder.cxx": {
        "75": ("yes", "", "no free parameters", "MnUserParameterState::VariableParameters"),
        "80 117 124 146 188 347 359": ("yes", "", "not converged or HESSE failed", "IsValid and the flags"),
        "85": ("part", "important", "negative EDM of the seed, which is returned as a valid minimum", "Edm() < 0"),
        "165 356": ("no", "important", "EDM above the goal, accepted because of the machine precision", ""),
        "255 266 305 311": ("no", "noise", "the matrix of one step was repaired", ""),
        "280": ("no", "noise", "line search without improvement, also at a converged minimum", ""),
        "299": ("part", "info", "EDM is NaN, the search stops", "IsAboveMaxEdm in most cases"),
    },
}


def main():
    source = Path(sys.argv[1]) / "math" / "minuit2"
    known = {}
    for file, groups in SITES.items():
        for lines, entry in groups.items():
            for line in lines.split():
                known[file, int(line)] = entry
    count = Counter()
    print("site\tlevel\tmessage\tcondition\tdata\timportance\twhere")
    for path in sorted([*(source / "src").glob("*.cxx"), *(source / "inc/Minuit2").glob("*.h")]):
        code = path.read_text()
        for match in CALL.finditer(code):
            line = code.count("\n", 0, match.start(1)) + 1
            level, message = match.groups()
            data, importance, condition, where = known.pop((path.name, line))
            count[data, importance] += 1
            message = message.strip('"').replace("\t", " ").strip()
            print(f"{path.name}:{line}", level, message, condition, data, importance, where, sep="\t")
    if known:
        raise SystemExit(f"not in the source: {sorted(known)}")
    for (data, importance), n in sorted(count.items()):
        print(f"{n:4} data={data} {importance}", file=sys.stderr)
    print(f"{sum(count.values()):4} sites", file=sys.stderr)


if __name__ == "__main__":
    main()
