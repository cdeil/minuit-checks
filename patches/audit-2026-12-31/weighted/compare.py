import csv
import math
import sys


def load(path):
    with open(path, newline="") as handle:
        return {
            tuple(int(row[key]) for key in ("model", "trial", "mode", "strategy", "replicated")): row
            for row in csv.DictReader(handle)
        }


def good(row):
    return row["valid"] == "1" and abs(float(row["gap"])) < 1e-5


before, after = map(load, sys.argv[1:])
assert before.keys() == after.keys()
controls = [key for key in before if key[2] == 0 or key[4] == 1]
weighted = [key for key in before if key[2] > 0 and key[4] == 0]
replication = [key for key in weighted if (*key[:4], 1) in after]
assert len(controls) == 1512 and len(weighted) == 1296 and len(replication) == 648

print("identical controls", sum(before[key] == after[key] for key in controls), "of", len(controls))
for label, result in [("baseline", before), ("patched", after)]:
    print(label, "weighted valid", sum(result[key]["valid"] == "1" for key in weighted))
    print(label, "weighted valid within 1e-5 Up", sum(good(result[key]) for key in weighted))
    print(label, "worst absolute weighted gap in Up", max(abs(float(result[key]["gap"])) for key in weighted))
    for field in ("numerical_error", "score_error", "curvature_error"):
        errors = [float(result[key][field]) for key in weighted]
        assert all(math.isfinite(error) for error in errors)
        print(label, "worst", field, "per unit weight", max(errors))
print("good weighted fits lost", sum(good(before[key]) and not good(after[key]) for key in weighted))
pairs = [(after[key], after[(*key[:4], 1)]) for key in replication]
print("matching weighted and replicated validity", sum(a["valid"] == b["valid"] for a, b in pairs), "of", len(pairs))
print("matching weighted and replicated calls", sum(a["calls"] == b["calls"] for a, b in pairs), "of", len(pairs))
for field in ("gap", "x", "y", "edm"):
    print("maximum replication difference in", field, max(abs(float(a[field]) - float(b[field])) for a, b in pairs))
