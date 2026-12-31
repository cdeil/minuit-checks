# PDG rounding in iminuit

Evidence for a rework of `iminuit.pdg_format`. "Before" is develop at `27c13b6c` plus
[iminuit #1386](https://github.com/scikit-hep/iminuit/pull/1386) and one follow-up commit.

## What the PDG specifies

Source: Review of Particle Physics, Introduction, section "Rounding":
[2024](https://pdg.lbl.gov/2024/reviews/rpp2024-rev-rpp-intro.pdf),
[2026](https://pdg.lbl.gov/2026/reviews/rpp2026-rev-rpp-intro.pdf). Both have the same text.

| Topic | PDG | iminuit |
|---|---|---|
| Three highest digits of the error 100 to 354 | two significant digits | same |
| 355 to 949 | one significant digit | same |
| 950 to 999 | round up to 1000, two significant digits | same |
| Value | same precision as the error | same |
| Asymmetric errors | the narrower one sets the precision of both | same |
| Asymmetric errors that differ by less than 10 % of their average | the average is shown as a symmetric error | not done, both are shown |
| Fit with many results | sometimes two digits for all | not done |

Not specified, so these are conventions of iminuit:

| Topic | Convention |
|---|---|
| Several errors | the smallest one sets the precision, `leader` selects another. The docstring attributes this to the LHCb Editorial Board. I found no public primary source for that |
| Digits of a float | those of the shortest decimal number that gives the float |
| Ties | away from zero |
| 354.5 or 949.5 | the digits are taken as they are: 354 and 949 |
| Error zero, infinite or NaN | cannot set the precision. Without another error: four digits after the leading digit of the value |
| Exponent | multiple of three, from the larger one of value and error |
| Trailing zeros | removed if all numbers have them, so `1 ± 1` and not `1.0 ± 1.0`. This hides one of the two digits of the PDG, a format option turns it off |
| Negative zero | `0` if no digits are shown, but `-0.00 ± 0.12` keeps its sign |

## Other implementations

NativeMinuit.jl was run. The others were not installed: their public source and tests were
read, and `implementations.py` contains our own model of the digit rule, not their code.

| Package | Digits | Differs from the PDG text or from iminuit |
|---|---|---|
| [uncertainties](https://github.com/lmfit/uncertainties) (Python) | as they are | Takes the digits from a scaled float |
| [sciform](https://github.com/jagerber48/sciform) (Python) | as they are, `Decimal` | Same rule as iminuit after the rework. Zero, NaN and infinite errors: no PDG rounding. Ties half to even |
| [postinfer](https://postinfer.readthedocs.io/en/latest/_modules/postinfer/report/pdg.html) (Python) | as they are | Implements the average for errors within 10 %, but at exactly 10 % too. NaN and infinite errors raise |
| [scinum](https://github.com/riga/scinum) (Python) | rounded to three digits first | 0.3546 has one digit, 0.9496 becomes 1.0 |
| [errors](https://github.com/r-quantities/errors) (R) | rounded to three digits first | Same as scinum. Its tests require 0.3549 to give 0.4 |
| [pdground](https://github.com/AAraKKe/pdground) (Ruby) | rounded to three digits first | Same as scinum |
| [sigfig](https://github.com/drakegroup/sigfig) (Python), style `PDG` | two digits with cutoff 35 | Another algorithm with the same result |
| [NativeMinuit.jl](https://github.com/fkguo/NativeMinuit.jl) (Julia) | rounded to three digits first | 0.3549 gives 0.4. 0.95 gives 0.9 and not 1.0, 0.045 gives 0.04: binary rounding |

"Rounded first" and "as they are" differ for 0.1 % of random errors. The PDG text says
"the three highest order digits of the error", which are 354 for 0.3549.

No PDG rounding was found in ROOT. LaTeX `siunitx` was not checked.

## Files

- `oracle.py`: the rule, written from the PDG text with integers and fractions only
- `check_oracle.py`: compares a version of `pdg_format.py` with it
- `compare_previous.py`: compares two versions call by call and explains each difference
- `implementations.py`, `timing.py`
- `results.txt`: output of all of them

## Result

1,578,600 calls against the reference: 0 differ after the rework, 68,178 before (most of them binary noise in digits beyond the 16th,
ties, and overflow for subnormal errors).

Moved in the clean-up of 31 December 2026. [The full page, patches and programs](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/iminuit/pdg-format) are in the Git history. All changes: [contribution log](../../../contributions/README.md).
