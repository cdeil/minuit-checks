#!/bin/bash
# Compiler wrapper: add the sanitizers only to the code of scipy.optimize.
# SAN=none builds without them, COV=1 builds for gcov instead.
# Called as san-cc (gcc) or san-c++ (g++). HiGHS is left out (third party).
[ "${SAN:-}" = none ] && { case "$0" in *++) exec ${REAL_CXX:-g++} "$@" ;; *) exec ${REAL_CC:-gcc} "$@" ;; esac; }
case "$0" in *++) real=${REAL_CXX:-g++} ;; *) real=${REAL_CC:-gcc} ;; esac
san=${SAN:-address,undefined,float-cast-overflow}
all="$*"
flags="-O1 -g -fno-omit-frame-pointer -fsanitize=$san -fsanitize-recover=all"
[ -n "${COV:-}" ] && flags="-O0 -g --coverage"
if [[ "$all" == *scipy/optimize/* && "$all" != *_highspy* ]]; then
    exec $real "$@" $flags
fi
exec $real "$@"
