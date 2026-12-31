# Columns: draw, goal, box, analytical, strategy, pass, valid, feasible,
# correct call count, excess cost, actual calls.
NF != 11 { exit 2 }
{
    key = $1 " " $2 " " $3 " " $4 " " $5
    if (NR == FNR) {
        keys[FNR] = key
        old[FNR] = $6
    } else if (keys[FNR] != key) exit 2
    if (FNR == 1) {
        good = gained = lost = missed = outside = mismatch = calls = 0
    }
    good += $6
    gained += $6 && !old[FNR]
    lost += !$6 && old[FNR]
    missed += $7 && !$6
    outside += !$8
    mismatch += !$9 && $8
    calls += $11
    if (FNR == 100000)
        print FILENAME, good, gained, lost, missed, outside, mismatch, calls
}
END { if (FNR != 100000 || NR != 400000) exit 2 }
