BEGIN { print "variant sample total pass rejected lost valid_misses calls" }
FNR == 1 { next }
{
    if (NF != 14 || ($1 != "stationary" && $1 != "search")) exit 2
    key = ""
    for (i = 1; i <= 7; i++) key = key " " $i
    ok = $8 == "pass"
    if (FNR == NR) {
        reference[FNR] = ok
        keys[FNR] = key
    } else if (keys[FNR] != key) exit 2
    if (!(FILENAME in variants)) files[++nv] = FILENAME
    variants[FILENAME]++
    j = FILENAME SUBSEP $1
    n[j]++
    good[j] += ok
    rejected[j] += $8 == "error"
    lost[j] += !ok && reference[FNR]
    missed[j] += $9 == "True" && !ok
    calls[j] += $11
}
END {
    for (i = 1; i <= nv; i++) {
        for (k = 1; k <= 2; k++) {
            f = files[i]
            sample = (k == 1 ? "stationary" : "search")
            j = f SUBSEP sample
            sub(/\.grid$/, "", f)
            if (n[j] != 1008) exit 2
            print f, sample, n[j], good[j], rejected[j], lost[j], missed[j], calls[j]
        }
    }
}
