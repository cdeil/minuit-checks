"""Use the candidate ROOT API in a scratch export of iminuit 27c13b6."""

import argparse
import re
from pathlib import Path


def substitute(path, pattern, replacement):
    text, count = re.subn(pattern, replacement, path.read_text(), flags=re.MULTILINE | re.DOTALL)
    if count != 1:
        raise ValueError(f"Expected a single match in {path}, got {count}")
    path.write_text(text)


def restore(source):
    path = source / "userparameterstate.cpp"
    substitute(path, r"^#include <type_traits>\n", "")
    substitute(
        path,
        r"            static_assert\(.*?\n\n            if \(tp.size\(\) != 10\)",
        "            if (tp.size() != 10)",
    )
    substitute(
        path,
        r"            struct Layout \{.*?            return st;",
        """            return MnUserParameterState(
                tp[6].cast<MnUserTransformation>(), tp[8].cast<std::vector<double>>(),
                tp[7].cast<MnUserCovariance>(), tp[9].cast<MnUserCovariance>(),
                tp[1].cast<bool>(), tp[2].cast<int>(), tp[3].cast<double>(),
                tp[4].cast<double>(), tp[5].cast<unsigned>(), tp[0].cast<bool>());""",
    )

    path = source / "usertransformation.cpp"
    substitute(path, r"^// Add a copy of the parameter\..*?^}\n\n", "")
    substitute(
        path,
        r"            MnUserTransformation tr;.*?            return tr;",
        """            return MnUserTransformation(
                tp[1].cast<std::vector<MinuitParameter>>(),
                tp[2].cast<std::vector<unsigned>>(), tp[3].cast<std::vector<double>>(),
                tp[0].cast<double>());""",
    )


def equality(source):
    classes = {
        "machineprecision.cpp": "MnMachinePrecision",
        "minuitparameter.cpp": "MinuitParameter",
        "usercovariance.cpp": "MnUserCovariance",
        "functionminimum_extra.cpp": "MnUserTransformation",
        "userparameterstate.cpp": "MnUserParameterState",
    }
    for file, cls in classes.items():
        substitute(source / file, rf"^bool operator==\(const {cls}&.*?^}}\n\n", "")
        substitute(
            source / "equal.hpp",
            rf"^class {cls};\n^bool operator==\(const {cls}&[^\n]*\n",
            "",
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("topic", choices=("restore", "equality"))
    parser.add_argument("source", type=Path, help="Scratch export of the iminuit repository")
    args = parser.parse_args()
    (restore if args.topic == "restore" else equality)(args.source / "src")


if __name__ == "__main__":
    main()
