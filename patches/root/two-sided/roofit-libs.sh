# Sourced by roofit.sh in a temporary build directory. Use ROOT's own
# header and source lists for the three libraries that accompany the tests.
build_roofit() {
    local src="$work/draft/roofit"
    local -a includes=(-DROOFIT_MULTIPROCESS -DROOFIT_BUILDS_ITSELF
        -I"$src/roofitcore/inc" -I"$src/roofit/inc" -I"$src/roofitcore/res"
        -I"$src/multiprocess/inc" -I"$src/multiprocess/res" -I"$src/batchcompute/res"
        -I"$work/draft/math/smatrix/inc" -I"$work/parent/math/minuit2/inc" -I"$ROOTSYS/include")
    flags=("${includes[@]}" -std=c++20 -pthread -O2 -DNDEBUG -Idraft/core/testsupport/inc)
    libs=(-L"$work/host" "${libs[@]}")
    export LD_LIBRARY_PATH="$work/host:$LD_LIBRARY_PATH"
    export ROOT_INCLUDE_PATH="$src/roofitcore/inc:$src/roofit/inc:$src/multiprocess/inc:$ROOT_INCLUDE_PATH"
    mkdir host
    local lib package dir linkdef count
    for lib in RooFitMultiProcess RooFitCore RooFit; do
        local -a extra=()
        case $lib in
            RooFitMultiProcess) package=multiprocess; count=12 ;;
            RooFitCore) package=roofitcore; count=206; linkdef=LinkDef.h; extra=(-lRooFitMultiProcess) ;;
            RooFit) package=roofit; count=66; linkdef=LinkDef1.h; extra=(-lRooFitCore -lRooFitMultiProcess) ;;
        esac
        dir="$work/host/$lib"
        mkdir "$dir"
        local list="$src/$package/CMakeLists.txt"
        awk -v dir="$src/$package" '$1~/^src\/.*\.cxx$/{print dir "/" $1}' "$list" > "$dir/list"
        if [[ $lib != RooFitMultiProcess ]]; then
            local -a headers
            mapfile -t headers < <(awk '/^set\([A-Z]+_HEADERS/{take=1;next}take && /^\)/{exit}take && $1~/\.h$/{print $1}' "$list")
            rootcling -f "$dir/G__$lib.cxx" -s "$work/host/lib$lib.so" -rml "lib$lib.so" \
                -rmf "$work/host/lib$lib.rootmap" -writeEmptyRootPCM "${includes[@]}" \
                "${headers[@]}" "$src/$package/inc/$linkdef"
            echo "$dir/G__$lib.cxx" >> "$dir/list"
        fi
        test "$(wc -l < "$dir/list")" -eq "$count"
        echo "Building $lib from $count translation units"
        xargs -P "${JOBS:-4}" -I% bash -c '
            dir=$1
            file=$2
            shift 2
            g++ "$@" -c "$file" -o "$dir/$(basename "$file" .cxx).o"
        ' _ "$dir" % -O2 -std=c++20 -fPIC -pthread -DNDEBUG "${includes[@]}" < "$dir/list"
        g++ -Wl,-soname,"lib$lib.so" -shared -Wl,--no-undefined -pthread -o "host/lib$lib.so" "$dir/"*.o \
            -Lhost -L"$ROOTSYS/lib" -Wl,-rpath-link,"$ROOTSYS/../root.libs" "${extra[@]}" \
            -lGraf -lTree -lFoam -lRooBatchCompute -lMinuit2 -lHist -lMatrix -lMathCore -lNet -lRIO -lCore
    done
}
