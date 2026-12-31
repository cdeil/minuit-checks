# Two functions, the same float32 values

Two smooth functions of one parameter, with one minimum each, give the same float32 value for every input. Their exact upper MINOS errors are 0.569 and 0.527. Minuit2 returns 0.548 for both. No program that sees only the rounded values can be within 3 % for both. [Move the point in the browser](https://christophdeil.com/minuit-checks/fit-cases/rounding.html).

```sh
uv run --python 3.14 --with iminuit==2.34.0 python -B checks/rounding/witness.py
# C++, from the scratch directory of ../../validation after "check.sh base"
bash checks/rounding/run.sh
```
