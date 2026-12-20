# A returned point is scored in physical space. Compare each method to the
# public PR on exactly the same problems in the same order within each build.
BEGIN {
    print "group variant n pass gained lost false_valid interior accurate_1pct calls over_1000"
}
FNR == 1 { next }
{
    if (NF != 17) exit 2
    key = ""
    for (i = 1; i <= 11; i++) key = key " " $i
    ok = $14 == 1 && tolower($13) !~ /(inf|nan)/ && $13 >= -1.e-8 && $13 <= 0.01
    if (FNR == NR) {
        reference[FNR] = ok
        keys[FNR] = key
    } else if (keys[FNR] != key) exit 2
    if (!(FILENAME in variants)) files[++nv] = FILENAME
    if (!($1 in groups)) names[++ng] = $1
    variants[FILENAME]++
    groups[$1]++
    j = FILENAME SUBSEP $1
    n[j]++
    good[j] += ok
    gained[j] += ok && !reference[FNR]
    lost[j] += !ok && reference[FNR]
    fp[j] += $14 == 1 && !ok
    eligible = $6 >= $7 && $4 - $6 >= $7
    eligibleCount[j] += eligible
    sigma[j] += eligible && ok && $15 == 1 && $16 >= 0.99 && $16 <= 1.01
    calls[j] += $17
    over[j] += $17 > 1000
}
END {
    if (nv != 10 || ng != 6) exit 2
    for (k = 1; k <= ng; k++) {
        for (i = 1; i <= nv; i++) {
            f = files[i]
            if (variants[f] != 15920) exit 2
            j = f SUBSEP names[k]
            sub(/\.txt$/, "", f)
            print names[k], f, n[j], good[j], gained[j], lost[j], fp[j], eligibleCount[j], sigma[j], calls[j], over[j]
        }
    }
}
