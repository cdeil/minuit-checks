"""Run from the project root with python3 -m checks.architecture.measure."""

import argparse
import ast
import json
import re
from pathlib import Path

from checks.inventory import PINS, select, snapshot

OUTPUT = Path(__file__).resolve().parents[2] / "docs/architecture/size.json"

# One primary responsibility per basename, including matching header and source.
NUMERICS = {
    "Search and derivatives": """
        VariableMetricBuilder VariableMetricEDMEstimator MnSeedGenerator
        MnLineSearch MnParabola MnParabolaFactory MnPoint NegativeG2LineSearch
        BFGSErrorUpdator DavidonErrorUpdator AnalyticalGradientCalculator
        HessianGradientCalculator InitialGradientCalculator Numerical2PGradientCalculator
        ExternalInternalGradientCalculator NumericalDerivator""",
    "HESSE, MINOS and contours": """
        MnHesse MnMinos MnFunctionCross MnCross MinosError MnContours ContoursError
        MnGlobalCorrelationCoeff MnCovarianceSqueeze""",
    "Matrix algebra and precision": """
        MnEigen MnMachinePrecision MnMatrix MnMatrixfwd MnPosDef""",
    "SIMPLEX, SCAN, combined": """
        SimplexBuilder SimplexParameters SimplexSeedGenerator ScanBuilder
        MnParameterScan CombinedMinimumBuilder""",
    "FUMILI": """
        FumiliBuilder FumiliChi2FCN FumiliErrorUpdator FumiliFCNAdapter FumiliFCNBase
        FumiliGradientCalculator FumiliMaximumLikelihoodFCN FumiliMinimizer
        FumiliStandardChi2FCN FumiliStandardMaximumLikelihoodFCN MnFumiliMinimize
        ParametricFunction""",
}

STATE = {
    "Parameters and transforms": """
        MinuitParameter MnParameterTransformation MnUserTransformation MnUserParameters
        MnUserParameterState MnUserCovariance""",
    "Minimum and state": """
        FunctionGradient FunctionMinimum MinimumError MinimumParameters MinimumSeed
        MinimumState""",
    "Entry points and dispatch": """
        MnApplication MnMigrad MnMinimize MnSimplex MnScan MnStrategy
        ModularFunctionMinimizer VariableMetricMinimizer SimplexMinimizer
        CombinedMinimizer ScanMinimizer MinimumBuilder MinimumSeedGenerator
        MinimumErrorUpdator GradientCalculator""",
    "Objective interfaces": "FCNAdapter FCNBase FCNGradientBase MnFcn MnUserFcn",
}

INTEGRATION = {
    "ROOT adapter and MPI": "Minuit2Minimizer TMinuit2TraceObject LinkDef MPIProcess MnConfig",
    "Messages, trace and plots": "MnPrint MnPrintImpl MnTraceObject MnPlot mnbins mntplot",
}

BINDINGS = {
    "Callback and derivatives": "fcn",
    "Algorithms and configuration": """
        application contours hesse machineprecision migrad minos scan simplex strategy""",
    "Results and serialization": """
        equal functionminimum functionminimum_extra functionminimum_pickle
        lasymmatrix lavector minimumstate""",
    "Parameters and covariance": """
        minuitparameter usercovariance userparameterstate usertransformation""",
    "Module and output": "main print printimpl pybind11",
}

PYTHON = {
    "Fit control and SciPy": "minuit minimize",
    "Models and costs": "cost",
    "Views, results and utilities": "util",
    "Formatting and widgets": "_repr_html _repr_text pdg_format ipywidget qtwidget",
    "Package, types and helpers": """
        __init__ _deprecated _hide_modules _optional_dependencies _parse_version
        _version experimental testing typing warnings""",
}

# Retain literal contents. Strip comments and preserve line boundaries.
CPP = re.compile(r"""//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'""")


def code_lines(path, lines):
    text = b"\n".join(lines).decode()
    if path.endswith((".py", ".pyi")):
        docs = set()
        for node in ast.walk(ast.parse(text)):
            if (
                isinstance(
                    node,
                    (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef),
                )
                and ast.get_docstring(node, clean=False) is not None
            ):
                doc = node.body[0]
                docs.update(range(doc.lineno, doc.end_lineno + 1))
        return sum(
            i not in docs and bool(line.strip()) and not line.lstrip().startswith(b"#")
            for i, line in enumerate(lines, 1)
        )
    stripped = CPP.sub(
        lambda m: "\n" * m[0].count("\n") if m[0].startswith("/") else m[0], text
    )
    return sum(bool(line.strip()) for line in stripped.splitlines())


def classify(files, groups):
    roles = {}
    for label, stems in groups.items():
        for stem in stems.split():
            if stem in roles:
                raise ValueError(f"Duplicate assignment {stem}")
            roles[stem] = label
    if groups and roles.keys() != {Path(p).stem for p in files}:
        raise ValueError(roles.keys() ^ {Path(p).stem for p in files})
    report = {name: {} for name in groups} or {"Tests and helpers": {}}
    for path, lines in sorted(files.items()):
        role = roles.get(Path(path).stem, "Tests and helpers")
        report[role][path] = [len(lines), code_lines(path, lines)]
    return report


def measure():
    root = snapshot("root", ["src", "inc", "test"])
    py = snapshot("iminuit", ["src", "tests"])
    native = select(root, "src", ".cxx", ".h") | select(root, "inc", ".h")
    groups = {
        "root": classify(native, NUMERICS | STATE | INTEGRATION),
        "bindings": classify(select(py, "src", ".cpp", ".hpp"), BINDINGS),
        "python": classify(select(py, "src/iminuit", ".py", ".pyi"), PYTHON),
        "root_tests": classify(select(root, "test", ".cxx", ".h"), {}),
        "iminuit_tests": classify(select(py, "tests", ".py"), {}),
    }
    # Direct, public, single inheritance only. Inspect the headers at this pin.
    bases = (
        "MnApplication",
        "ModularFunctionMinimizer",
        "MinimumBuilder",
        "MinimumSeedGenerator",
        "GradientCalculator",
        "MinimumErrorUpdator",
    )
    children = {name: [] for name in bases}
    for path, lines in native.items():
        if path.startswith("inc/Minuit2/"):
            for name, base in re.findall(
                rb"^class (\w+) : public (\w+) \{", b"\n".join(lines), re.MULTILINE
            ):
                if base.decode() in children:
                    children[base.decode()].append(name.decode())
    pins = {k: PINS[k] for k in ("root", "iminuit")}
    for key, portions in groups.items():
        items = [sizes for group in portions.values() for sizes in group.values()]
        print(key, len(items), sum(i[0] for i in items), sum(i[1] for i in items))
    return {
        "pins": pins,
        "groups": groups,
        "root_sections": [list(section) for section in (NUMERICS, STATE, INTEGRATION)],
        "children": children,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    result = json.dumps(measure(), indent=2, ensure_ascii=False) + "\n"
    if args.write:
        OUTPUT.write_text(result, encoding="utf-8")
    elif result != OUTPUT.read_text(encoding="utf-8"):
        raise SystemExit(
            "Architecture data changed. Review the counts and use --write."
        )
