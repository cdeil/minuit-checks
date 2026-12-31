#!/usr/bin/env bash
# build-root.sh PROGRAM ROOT_BUILD: build rootlevel.cxx or roofit.cxx against a ROOT build with RooFit
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
c++ -std=c++20 -O1 -g -I"$2/include" "$here/$1.cxx" -L"$2/lib" -lRooFitCore -lMathCore -lHist -lRIO -lCore -Wl,-rpath,"$2/lib" -o "$1"
