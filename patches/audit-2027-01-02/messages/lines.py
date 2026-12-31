import re, sys
from collections import Counter
c = Counter(bool(re.fullmatch(rb"\[Warn\] Thread message of thread \d end", l)) for l in open(sys.argv[1], "rb").read().split(b"\n")[:-1])
print("whole lines", c[True], "broken lines", c[False])
