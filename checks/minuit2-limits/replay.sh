#!/usr/bin/env bash
# Compile only the transformation routines. No archived source is redistributed.
# replay.sh --write regenerates docs/limits/native.json. Use --check to verify it.
set -euo pipefail
case "${1:-}" in
    ''|--write|--check) ;;
    *) echo "Usage: $0 [--write|--check]" >&2; exit 2 ;;
esac
dir=$(cd "$(dirname "$0")" && pwd)
base="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
mkdir -p "$base"
tmp=$(mktemp -d "$base/roundtrip.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
cp "$dir/narrow.diff" "$tmp/"
cd "$tmp"

curl --retry 3 -fsSL https://data.mendeley.com/public-api/zip/9xhf4zk3vr/download/1 -o archive.zip
unzip -p archive.zip '*acwh_v1_0.gz' > deck.gz
echo 'e47d5202cd687a855b74838acefe601e27e8bc4cb329b4e50abd07c7175c76c0  deck.gz' | shasum -a 256 -c -
gzip -dc deck.gz | sed -n '/ACWH1090$/,/ACWH1123$/p; /ACWH2108$/,/ACWH2159$/p' > routines.f
cat > driver.f90 <<'FORTRAN'
program roundtrip
  implicit none
  real :: u(30), werr(30), alim(30), blim(30), angles(2), pintf, x
  integer :: nam(30), maxext, nu, lcode(30), lcorsp(30), limset, power
  common /parext/ u, nam, werr, maxext, nu
  common /limits/ alim, blim, lcode, lcorsp, limset
  nu = 1
  lcode(1) = 4
  lcorsp(1) = 1
  alim(1) = 0.
  x = 1.5
  do power = 6, 12, 3
    blim(1) = 10.**power
    angles(1) = pintf(x, 1)
    call intoex(angles)
    print *, 'ACWH', blim(1), u(1)
  end do
end program
FORTRAN
gfortran -std=legacy -fdefault-real-8 -fno-align-commons routines.f driver.f90 -o archive
./archive | tee acwh.out

cernlib=https://raw.githubusercontent.com/apc-llc/cernlib/ef83476ab09eed4972aff95685fcb27c24e6a18c/2006/src/packlib/minuit
mkdir -p code minuit
for file in code/mn{cler,exin,inex,init,pint,rset,tiny,warn}.F minuit/{pilot.h,d506dp.inc,d506cm.inc}; do
    curl --retry 3 -fsSL "$cernlib/$file" -o "$file"
done
cat > driver.F <<'FORTRAN'
#include "minuit/pilot.h"
      program replay
#include "minuit/d506dp.inc"
#include "minuit/d506cm.inc"
      call mninit(5,6,7)
      npar = 1
      nexofi(1) = 1
      nvarl(1) = 4
      alim(1) = 0
      do k = 6, 12, 3
         blim(1) = 10.d0**k
         u(1) = 1.5d0
         call mnexin(x)
         call mninex(x)
         print *, 'CERNLIB', blim(1), u(1), limset
      enddo
      end

C     Tell MNINIT this is a batch job. No terminal detection needed.
      logical function intrac(dummy)
      double precision dummy
      intrac = .false.
      end
FORTRAN
gfortran -std=legacy -I. driver.F code/*.F -o cernlib
./cernlib | tee cernlib.out

# Isolate the effect of the default-real argument to ATAN in MNINIT.
sed 's/ATAN(1.0)/ATAN(1.0D0)/' code/mninit.F > init8.F
echo 'CERNLIB with double-precision ATAN'
gfortran -std=legacy -I. driver.F init8.F code/mn{cler,exin,inex,pint,rset,tiny,warn}.F -o atan8
./atan8 | tee atan8.out

root=https://raw.githubusercontent.com/root-project/root/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2
mkdir -p math/minuit2/{inc/Minuit2,src}
for name in MnParameterTransformation MnMachinePrecision; do
    for file in "inc/Minuit2/$name.h" "src/$name.cxx"; do
        curl --retry 3 -fsSL "$root/$file" -o "math/minuit2/$file"
    done
done
cat > driver.cxx <<'CPP'
#include "Minuit2/MnMachinePrecision.h"
#include "Minuit2/MnParameterTransformation.h"
#include <cstdio>
#include <initializer_list>
int main() {
    ROOT::Minuit2::SinParameterTransformation t;
    for (double width : {1e6, 1e9, 1e12}) {
        double angle = t.Ext2int(1.5, width, 0, ROOT::Minuit2::MnMachinePrecision{});
        std::printf("ROOT %.0e %.17g\n", width, double(t.Int2ext(angle, width, 0)));
    }
}
CPP
for version in stock narrow; do
    echo "ROOT $version"
    if [[ $version == narrow ]]; then patch -p1 < narrow.diff; fi
    c++ -std=c++17 -Imath/minuit2/inc driver.cxx math/minuit2/src/*.cxx -o cpp
    ./cpp | tee $version.out
done

rust=https://raw.githubusercontent.com/machine-made/minuit2-rs/bf6f3680fa36c62ff5e6a6198c731d9e69324828/src
mkdir transform
for file in precision.rs transform/{mod,sin,sqrt_low,sqrt_up}.rs; do
    curl --retry 3 -fsSL "$rust/$file" -o "$file"
done
cat > driver.rs <<'RUST'
pub mod precision;
pub mod transform;
use transform::{ParameterTransform, SinTransform};
fn main() {
    for w in [1e6, 1e9, 1e12] {
        let angle = SinTransform.ext2int(1.5, w, 0., &precision::MnMachinePrecision::new());
        println!("Rust {w:e} {}", SinTransform.int2ext(angle, w, 0.));
    }
}
RUST
rustc --edition 2024 driver.rs -o rust
./rust | tee rust.out

if [[ -n ${1:-} ]]; then
    node "$dir/native.mjs" > native.json
    if [[ $1 == --write ]]; then
        cp native.json "$dir/../../docs/limits/native.json"
    else
        NATIVE_REPLAY="$tmp/native.json" node --test "$dir/math.test.mjs"
    fi
fi
