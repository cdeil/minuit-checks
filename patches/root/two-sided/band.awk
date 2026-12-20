# Compare the same inputs to the parent, including cases lost and gained.
FNR == 1 { n = pass = gained = lost = miss = 0 }
$1 == "trial" {
    ok = $9; valid = $10
    key = $2 FS $3 FS $4 FS $5 FS $6 FS $7 FS $8
}
NF == 13 && ($1 == "0" || $1 == "1") {
    valid = $10; ok = valid && $9 >= -1e-8 && $9 <= .01
    key = $1 FS $2 FS $3 FS $4 FS $5 FS $6 FS $7
}
key != "" {
    ++n
    if (NR == FNR) {
        reference[n] = ok
        labels[n] = key
    } else if (labels[n] != key) exit 2
    pass += ok
    gained += ok && !reference[n]
    lost += !ok && reference[n]
    miss += !ok && valid
    key = ""
    if (n == expected) {
        print FILENAME, pass, gained, lost, miss
        ++sets
    }
    if (n > expected) exit 2
}
END { if (sets != 4) exit 2 }
