# Test a change to Minuit2

These scripts compare a patch for ROOT Minuit2 with the unmodified code. The reference is [ROOT 5a24534344](https://github.com/root-project/root/tree/5a24534344ecfc010308504c07caa97495aa58d6/math/minuit2). They need Bash, Git, CMake, Ninja, rsync, curl, a C++17 compiler and Python 3.11. Everything is built in a scratch directory. The ROOT clone is only read.

## Unit tests

```sh
scripts=$PWD/validation
scratch=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/minuit2-validation
bash "$scripts/prepare.sh" "$HOME/code/oss/root" "$scratch"
cd "$scratch"
bash "$scripts/check.sh" base              # always first
cp /path/to/topic.patch patches/
bash "$scripts/check.sh" topic
python3 "$scripts/evidence.py" base topic  # table of the results
```

`check.sh topic` first runs the new tests against the reference. They should fail there: read `logs/topic/before`. Then it builds the patch in Release and in Debug with assertions and AddressSanitizer, and runs the 30 unit tests, the new ones, and 14 CTests. A patch must contain everything it depends on.

On Linux the reference leaks 1,424 bytes ([#24879](https://github.com/root-project/root/pull/24879) fixes it). Set `ASAN_OPTIONS=detect_leaks=0` to see other errors.

## 252,000 fits

```sh
python3 "$scripts/measure.py" base topic            # run
python3 "$scripts/deltas.py" base topic             # which records differ
python3 "$scripts/measure.py" --follow base topic   # with MINOS, contours and HESSE
python3 "$scripts/after.py" topic
python3 "$scripts/precise.py" topic                 # every digit, every call
python3 "$scripts/profile_levels.py" --all topic    # needs NumPy and SciPy
```

[machine_limit.cxx](machine_limit.cxx) makes 12,000 functions with two to four parameters and a known minimum. Each is fitted under 21 conditions: three strategies, single precision, noise and large constants. So the number is not 252,000 independent problems. Random numbers differ between C++ libraries: compare only runs of the same machine. Add `--fits 4` for a quick try.

[profile_levels.py](profile_levels.py) is the strict check. It minimizes the profile independently and tells for each MINOS side and contour that is new, lost or moved whether it is right. Use `--allow-parent-change` if the patch also moves the minimum.

These fits do not use FUMILI, the combined minimizer, NaN or gradients of the user. For those see the [call matrix](../notes/function-calls/).

## Your own program

```sh
bash "$scripts/probe.sh" topic program.cxx program && ./program
```

[hesse-grid.cxx](hesse-grid.cxx) is an example: HESSE with a small, a normal and a large call limit.

## ROOT with RooFit

```sh
JOBS=6 bash "$scripts/prepare-full.sh" "$HOME/code/oss/root"   # after all patches are in patches/
python3 "$scripts/full.py" --jobs 6 topic
```

This takes hours the first time. It compares the tests by name and stops with an error if one changes. The reference passes 720 of 721 on macOS arm64 and 724 of 725 on Linux x86-64. `testHistFactory` fails there.

The scripts have tests: `cd validation && python3 -m unittest -q`.

The results of the changes tested so far are in the [ROOT queue](../contributions/root-queue.md#tests-of-all-of-them-together). [Earlier results by patch](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/validation-1231/results.md) are in the Git history.
