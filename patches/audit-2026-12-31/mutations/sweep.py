#!/usr/bin/env python3
"""Build a pinned standalone Minuit2 and replay single-source mutations in scratch."""

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
REF = "5a24534344ecfc010308504c07caa97495aa58d6"
PATHS = (
    "math/minuit2",
    "math/mathcore/inc",
    "math/mathcore/src",
    "core/foundation/inc",
    "LICENSE",
    "LGPL2_1.txt",
)


def logged(args, log, *, cwd=None, timeout=None, env=None):
    with log.open("wb") as out:
        return subprocess.run(
            args,
            cwd=cwd,
            stdout=out,
            stderr=subprocess.STDOUT,
            timeout=timeout,
            env=env,
            check=False,
        ).returncode


def require(args, log, *, cwd=None):
    if logged(args, log, cwd=cwd) != 0:
        raise RuntimeError(f"command failed; see {log}")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(work, root, source, gtest, jobs):
    work.mkdir(parents=True, exist_ok=True)
    if any(work.iterdir()):
        raise RuntimeError("prepare requires an empty scratch directory")
    staged = work / "source"
    staged.mkdir()
    git = ["git", "-C", str(root)]
    if source is None:
        with subprocess.Popen(
            [*git, "archive", REF, *PATHS], stdout=subprocess.PIPE
        ) as archive:
            with tarfile.open(fileobj=archive.stdout, mode="r|") as files:
                files.extractall(staged, filter="data")
            if archive.wait() != 0:
                raise RuntimeError("could not export pinned ROOT source")
    else:
        entries = subprocess.check_output(
            [*git, "ls-tree", "-r", "-z", REF, "--", *PATHS]
        )
        for record in entries.rstrip(b"\0").split(b"\0"):
            header, raw_path = record.split(b"\t", 1)
            _, kind, sha = header.split()
            path = os.fsdecode(raw_path)
            data = (source / path).read_bytes()
            blob = b"blob " + str(len(data)).encode() + b"\0" + data
            if kind != b"blob" or hashlib.sha1(blob).hexdigest().encode() != sha:
                raise RuntimeError(f"the supplied source differs from {REF} at {path}")
            target = staged / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    if not (staged / "math/minuit2/src/MnHesse.cxx").is_file():
        raise RuntimeError("missing standalone sources")

    compiler = shutil.which(os.environ.get("CXX", "c++"))
    if compiler is None:
        raise RuntimeError("set CXX to a C++ compiler executable")
    build = work / "build"
    gt_build = work / "gtest-build"
    require(
        [
            "cmake",
            "-G",
            "Ninja",
            "-S",
            str(staged / "math/minuit2"),
            "-B",
            str(build),
            "-DCMAKE_BUILD_TYPE=Release",
            "-DCMAKE_EXPORT_COMPILE_COMMANDS=ON",
            "-DCMAKE_CXX_COMPILER=" + compiler,
        ],
        work / "configure.log",
    )
    require(
        [
            "cmake",
            "-G",
            "Ninja",
            "-S",
            str(gtest),
            "-B",
            str(gt_build),
            "-DCMAKE_BUILD_TYPE=Release",
            "-DBUILD_GMOCK=OFF",
            "-DCMAKE_CXX_COMPILER=" + compiler,
        ],
        work / "gtest-configure.log",
    )
    require(
        ["cmake", "--build", str(gt_build), "--parallel", str(jobs)],
        work / "gtest-build.log",
    )
    require(
        ["cmake", "--build", str(build), "--parallel", str(jobs)],
        work / "prepare-build.log",
    )
    settings = {
        "ref": REF,
        "compiler": compiler,
        "compiler_version": subprocess.check_output(
            [compiler, "--version"], text=True
        ).splitlines()[0],
        "platform": f"{platform.system()} {platform.machine()}",
        "gtest_include": str(gtest / "googletest/include"),
        "pristine": {
            str(path.relative_to(staged / "math/minuit2")): digest(path)
            for path in sorted((staged / "math/minuit2/src").glob("*.cxx"))
        },
    }
    (work / "settings.json").write_text(json.dumps(settings, indent=2) + "\n")


def flags(work, settings):
    source = work / "source"
    return [
        settings["compiler"],
        "-std=c++17",
        "-O2",
        "-DNDEBUG",
        "-pthread",
        "-DMATHCORE_STANDALONE",
        "-DROOT_Math_VecTypes",
        "-I" + str(source / "math/minuit2/inc"),
        "-I" + str(source / "math/mathcore/inc"),
        "-I" + str(source / "core/foundation/inc"),
        "-I" + settings["gtest_include"],
    ]


def compile_tests(work, settings, name, source, logs):
    binaries = work / "test-binaries"
    binaries.mkdir(exist_ok=True)
    require(
        [*flags(work, settings), "-c", str(source), "-o", str(binaries / f"{name}.o")],
        logs / f"compile-{name}.log",
    )


def relink_test(work, settings, name, logs):
    libs = [work / "build/lib" / lib for lib in ("libMinuit2.a", "libMinuit2Math.a")]
    libs += [
        work / "gtest-build/lib" / lib for lib in ("libgtest_main.a", "libgtest.a")
    ]
    target = work / "test-binaries" / name
    require(
        [
            settings["compiler"],
            "-pthread",
            str(target.parent / f"{name}.o"),
            *map(str, libs),
            "-o",
            str(target),
        ],
        logs / f"link-{name}.log",
    )
    return target


def test_results(args, logs, name, *, ctest=False, cwd=None, env=None):
    report = logs / f"{name}.xml"
    args = (
        [*args, "--output-junit", str(report)]
        if ctest
        else [*args, f"--gtest_output=xml:{report}"]
    )
    try:
        code = logged(
            args, logs / f"{name}.log", cwd=cwd, timeout=120 if ctest else 30, env=env
        )
    except subprocess.TimeoutExpired:
        return {"result": "timeout", "count": 0, "failed": []}
    if not ctest and code < 0:
        return {"result": "signal", "count": 0, "failed": [], "signal": -code}
    if not report.is_file():
        raise RuntimeError(f"{name} produced no test report; see {logs}")
    cases = ET.parse(report).getroot().findall(".//testcase")
    if not cases or any(
        case.get("status") in {"notrun", "disabled"} or case.find("skipped") is not None
        for case in cases
    ):
        raise RuntimeError(f"incomplete {name} report; see {logs}")
    failures = [
        f"{case.get('classname')}.{case.get('name')}" if not ctest else case.get("name")
        for case in cases
        if case.find("failure") is not None or case.find("error") is not None
    ]
    if bool(code) != bool(failures):
        raise RuntimeError(f"test exit and report disagree; see {logs}")
    return {
        "result": "failed" if failures else "passed",
        "count": len(cases),
        "failed": failures,
    }


def replace_once(data, item):
    old, new = item["old"].encode(), item["new"].encode()
    if old == new or data.count(old) != 1:
        raise RuntimeError(f"{item['id']}: mutation must replace one unique fragment")
    return data.replace(old, new)


def mutations(path, selected):
    items = json.loads(path.read_text())
    ids = {item["id"] for item in items}
    if len(ids) != len(items) or not set(selected) <= ids:
        raise RuntimeError("duplicate or unknown mutation IDs")
    if any(
        Path(item["id"]).name != item["id"]
        or item["id"] in {"", ".", "..", "baseline", "unchanged-rebuild", "restored"}
        for item in items
    ):
        raise RuntimeError("mutation IDs must be ordinary directory names")
    return [item for item in items if not selected or item["id"] in selected]


def sweep(work, jobs, manifest, selected, probes, label, reverse):
    settings = json.loads((work / "settings.json").read_text())
    if settings["ref"] != REF:
        raise RuntimeError("build is from a different ROOT revision")
    logs = work / label
    logs.mkdir()
    source = work / "source/math/minuit2"
    suites = {"unit": source / "test/testMinuit2.cxx", **probes}
    items = mutations(manifest, selected)
    if any(item["path"] not in settings["pristine"] for item in items):
        raise RuntimeError(
            "mutations must target translation units from the pinned Minuit2 source"
        )
    if any(
        digest(source / path) != checksum
        for path, checksum in settings["pristine"].items()
    ):
        raise RuntimeError(
            "scratch source differs from the prepared source; prepare a new scratch build"
        )
    if reverse:
        items.reverse()
    pristine = {item["path"]: (source / item["path"]).read_bytes() for item in items}
    for item in items:
        replace_once(pristine[item["path"]], item)
    for name, file in suites.items():
        compile_tests(work, settings, name, file, logs)

    commands = json.loads((work / "build/compile_commands.json").read_text())
    objects = {
        str(Path(entry["file"]).relative_to(source)): work / "build" / entry["output"]
        for entry in commands
        if Path(entry["file"]).is_relative_to(source) and "output" in entry
    }

    def evaluate(id_, path=None, expected_object=None):
        target = logs / id_
        target.mkdir()
        require(
            ["cmake", "--build", str(work / "build"), "--parallel", str(jobs)],
            target / "build.log",
        )
        if (
            path is not None
            and Path(path).name not in (target / "build.log").read_text()
        ):
            raise RuntimeError(f"{id_}: changed translation unit was not rebuilt")
        ctest = [
            "ctest",
            "--test-dir",
            str(work / "build"),
            "--parallel",
            "1",
            "--output-on-failure",
            "--timeout",
            "30",
        ]
        # ExampleCMakeBuild configures another CMake project. Use the same C++ ABI.
        ctest_env = {**os.environ, "CXX": settings["compiler"]}
        outcome = {
            "id": id_,
            "ctest": test_results(ctest, target, "ctest", ctest=True, env=ctest_env),
        }
        if expected_object is not None:
            outcome["object_changed"] = digest(objects[path]) != expected_object
        for name in suites:
            executable = relink_test(work, settings, name, target)
            outcome[name] = test_results(
                [str(executable), "--gtest_color=no"], target, name, cwd=work
            )
        (target / "result.json").write_text(json.dumps(outcome, indent=2) + "\n")
        print(json.dumps(outcome), flush=True)
        return outcome

    baseline = evaluate("baseline")
    expectations = {"ctest": 14, "unit": 30}
    for name in (*suites, "ctest"):
        result = baseline[name]
        if result["result"] != "passed" or result["count"] != expectations.get(
            name, result["count"]
        ):
            raise RuntimeError(f"baseline failed for {name}; see {logs}")
    if not items:
        return
    pristine_objects = {path: digest(objects[path]) for path in pristine}
    first = items[0]["path"]
    (source / first).write_bytes(pristine[first])
    control = evaluate("unchanged-rebuild", first, pristine_objects[first])
    if control["object_changed"]:
        raise RuntimeError("unchanged rebuild compiled a different object")
    for name in (*suites, "ctest"):
        if control[name] != baseline[name]:
            raise RuntimeError(f"unchanged rebuild failed for {name}")

    active = None
    try:
        for item in items:
            path = item["path"]
            if active is not None and active != path:
                (source / active).write_bytes(pristine[active])
            active = path
            (source / path).write_bytes(replace_once(pristine[path], item))
            outcome = evaluate(item["id"], path, pristine_objects[path])
            for name in (*suites, "ctest"):
                result = outcome[name]
                if (
                    result["result"] in {"passed", "failed"}
                    and result["count"] != baseline[name]["count"]
                ):
                    raise RuntimeError(
                        f"{item['id']}: {name} ran a different number of tests"
                    )
    finally:
        if active is not None:
            (source / active).write_bytes(pristine[active])
    restored = evaluate("restored", active, pristine_objects[active])
    if restored["object_changed"]:
        raise RuntimeError("restored source compiled a different object")
    if any(
        digest(source / path) != checksum
        for path, checksum in settings["pristine"].items()
    ):
        raise RuntimeError("restored source differs from the prepared source")
    for name in (*suites, "ctest"):
        if restored[name] != baseline[name]:
            raise RuntimeError(f"restored baseline failed for {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=3)
    sub = parser.add_subparsers(dest="action", required=True)
    setup = sub.add_parser("prepare")
    setup.add_argument("--root", type=Path, required=True)
    setup.add_argument("--gtest", type=Path, required=True)
    setup.add_argument(
        "--source", type=Path, help="verify and copy a pre-extracted pinned source tree"
    )
    run = sub.add_parser("run")
    run.add_argument("--manifest", type=Path, default=HERE / "mutants.json")
    run.add_argument(
        "--id",
        action="append",
        default=[],
        help="replay only this mutation ID; may repeat",
    )
    run.add_argument(
        "--probe", action="append", default=[], help="additional GoogleTest sources"
    )
    run.add_argument("--label", default="run")
    run.add_argument("--reverse", action="store_true", help="replay in reverse order")
    args = parser.parse_args()
    work = args.work.resolve()
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    if args.action == "prepare":
        prepare(work, args.root.resolve(), args.source, args.gtest.resolve(), args.jobs)
    else:
        if Path(args.label).name != args.label or args.label in {"", ".", ".."}:
            parser.error("--label must be an ordinary directory name")
        probes = {Path(file).stem: Path(file).resolve() for file in args.probe}
        if len(probes) != len(args.probe) or any(
            name in {"ctest", "unit"} for name in probes
        ):
            parser.error(
                "probe filenames must have distinct stems, apart from unit and ctest"
            )
        sweep(work, args.jobs, args.manifest, args.id, probes, args.label, args.reverse)


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as err:
        sys.exit(str(err))
