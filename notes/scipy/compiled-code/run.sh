#!/bin/bash
# usage: run.sh <scratch dir> <name> <python arguments...>   (after build.sh)
dir=$(realpath "$1"); name=$2; shift 2
py=$dir/venv-$name/bin/python
site=$(ls -d "$dir/inst-$name"/lib*/python3*/site-packages | head -1)
export PYTHONPATH=$site PYTHONMALLOC=malloc OPENBLAS_NUM_THREADS=1
export REAL_BLAS=$(ls "$dir/venv-$name"/lib/python3*/site-packages/scipy_openblas32/lib/libscipy_openblas*.so | head -1)
check=$dir/blas_check.so
[ -f "$check" ] || { "$py" -I "$(dirname "$0")/blas_check.py" > "$dir/blas_check.c" && gcc -shared -fPIC -g -w -o "$check" "$dir/blas_check.c" -ldl; }
if [ -n "${TSAN:-}" ]; then
    unset PYTHONMALLOC
    export LD_PRELOAD="$(gcc -print-file-name=libtsan.so) $(gcc -print-file-name=libstdc++.so.6)"
    export TSAN_OPTIONS="halt_on_error=0:history_size=4:ignore_noninstrumented_modules=1"
    exec setarch -R "$py" "$@"
fi
export LD_PRELOAD="$(gcc -print-file-name=libasan.so) $(gcc -print-file-name=libubsan.so) $(gcc -print-file-name=libstdc++.so.6) $check"
export ASAN_OPTIONS="detect_leaks=0:halt_on_error=0:allocator_may_return_null=1:use_sigaltstack=0:detect_stack_use_after_return=1:${ASAN_EXTRA:-}"
export UBSAN_OPTIONS="print_stacktrace=1:halt_on_error=0"
exec "$py" "$@"
