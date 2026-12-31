"""Independent reference for the PDG rounding rule, written from the text of the Review
of Particle Physics. Integers and fractions only: no binary arithmetic, no decimal module.
"""

import re
from fractions import Fraction


def digits(x):
    """Write |x| as (integer, power of ten), from the shortest repr of the number."""
    m = re.fullmatch(r"-?(\d+)(?:\.(\d*))?(?:e([+-]?\d+))?", str(x).lower())
    whole, frac, power = m[1], m[2] or "", int(m[3] or 0)
    return int(whole + frac), power - len(frac)


def exact(x):
    n, p = digits(x)
    r = n * Fraction(10) ** p
    return -r if str(x).startswith("-") else r


def last_digit(error):
    """Power of ten of the last digit shown, given the error."""
    n, p = digits(error)
    s = str(n)
    first = p + len(s) - 1
    three = int((s + "00")[:3])
    if 100 <= three <= 354:
        return first - 1  # two significant digits
    if 355 <= three <= 949:
        return first  # one significant digit
    return first  # rounded up to 1000, two significant digits of the new number


def rounded(x, last):
    """Multiple of 10**last nearest to x, ties away from zero."""
    q = abs(exact(x)) / Fraction(10) ** last
    n = (2 * q.numerator + q.denominator) // (2 * q.denominator)
    r = n * Fraction(10) ** last
    return -r if str(x).startswith("-") else r


def is_tie(x, last):
    return (2 * abs(exact(x)) / Fraction(10) ** last) % 2 == 1


def reference(value, errors, leading=None):
    """Return the power of ten of the last digit, and the rounded numbers."""
    usable = [e for e in (leading or errors) if e != 0]
    last = last_digit(min(usable, key=lambda e: abs(exact(e))))
    if 950 <= int(
        (str(digits(min(usable, key=lambda e: abs(exact(e))))[0]) + "00")[:3]
    ):
        e = min(usable, key=lambda e: abs(exact(e)))
        assert rounded(e, last) == Fraction(10) ** (last + 1)  # "round up to 1000"
    return last, [rounded(x, last) for x in (value, *errors)]
