# The diagnostic may only change the accuracy column in the two drivers.
FNR == 1 { next }
{
    direct = suite == "curvature"
    accurate = direct ? $9 == 3 : $11 == 1
    if (direct) $9 = "-"
    else $11 = "-"
    if (NR == FNR) {
        rows[FNR] = $0
        reference[FNR] = accurate
        next
    }
    if ($0 != rows[FNR] || (accurate && !reference[FNR])) exit 2
    n++
    downgraded += reference[FNR] && !accurate
    if (!direct && !($5 == 1.5 && $10 == 1 && $9 >= -1e-8 && $9 <= .01)) next
    good = direct ? $7 >= .99 && $7 <= 1.01 : $12 >= .95 && $12 <= 1.05
    before += reference[FNR] && !good
    after += accurate && !good
    kept += accurate && good
    lost += reference[FNR] && good && !accurate
}
END {
    if (n != (direct ? 2268 : 1920) || NR != 2 * (n + 1)) exit 2
    print suite, n, downgraded, before, after, kept, lost
}
