#!/usr/bin/env bash
# assert.sh NAME: compile testFitter.cxx with assertions against the current full build
set -uo pipefail
name=$1
c++ $(build/bin/root-config --cflags) -UNDEBUG -O1 -g -Isrc/core/test_support/inc -Igtest/googletest/include src/math/mathcore/test/testFitter.cxx \
  $(build/bin/root-config --libs) gt/lib/libgtest_main.a gt/lib/libgtest.a -Wl,-rpath,"$PWD/build/lib" -o "assert-$name" > "assert-$name.compile" 2>&1 || { echo "$name assert COMPILE-FAILED"; exit 1; }
"./assert-$name" --gtest_filter='UnBinData.*' > "assert-$name.log" 2>&1; echo "$name with-assertions rc=$?"; tail -2 "assert-$name.log"
