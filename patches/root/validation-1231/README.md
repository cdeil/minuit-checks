# Building the standalone checks

The reference is [ROOT 5a24534344](https://github.com/root-project/root/tree/5a24534344ecfc010308504c07caa97495aa58d6/math/minuit2). Use Bash, Git, CMake, Ninja, a C++17 compiler, rsync, tar, curl and shasum. Run from the minuit-checks root. The optional `GTEST_ARCHIVE` points to a local copy of the GoogleTest 1.17.0 release tarball. Either way the archive is checked against the digest in ROOT.

```sh
scripts=$PWD/patches/root/validation-1231
scratch=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/minuit2-validation
bash "$scripts/prepare.sh" "$HOME/code/oss/root" "$scratch"
cd "$scratch"
bash "$scripts/check.sh" base
```

The first command to build a variant must be `check.sh base`. The output under `bin/base` is used by subsequent comparisons. The baseline uses 30 gtests from `testMinuit2.cxx` in Release, the same tests with assertions and AddressSanitizer, and 14 standalone CTests in Release. The full ROOT build is separate. The [skill example runner](../../../skills/check_examples.py) can use this directory with `--standalone "$scratch"`.

On Linux, the baseline has a leak in move assignment of the matrix types. To separate invalid accesses from the known leak, run `ASAN_OPTIONS=detect_leaks=0 bash "$scripts/check.sh" base` and also run `env -u ASAN_OPTIONS bin/base/Debug --gtest_brief=1`. Record the leak result separately on each variant, including the repair. Keep leak detection enabled when testing the repair.

Copy a patch against that revision to `patches/topic.patch` in the scratch directory and run `bash "$scripts/check.sh" topic`. Use a short name containing lower-case letters, digits or hyphens. The scratch copy is restored from the reference, so each patch should include its dependencies. The script runs the new test file against the original headers and library first. Review `logs/topic/link-before` and `logs/topic/before` for the expected missing API or failing assertion. A compilation failure for any other reason is inconclusive. The Release and Debug builds use the new source and tests. The default parallelism is four and can be changed with `JOBS`.
