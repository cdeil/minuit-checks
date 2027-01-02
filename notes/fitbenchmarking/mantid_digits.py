# Mantid 7.0.0 passes a function to EvaluateFunction as text with 6 digits.
import mantid.simpleapi as m
import numpy as np
f = m.FunctionFactory.createInitialized("name=LinearBackground,A0=5986,A1=0")
w = m.FunctionWrapper(f)
for v in (5986.0, 5986.001, 5986.00598612345):
    print("parameter", repr(v), "model at x = 1:", w(np.array([1.0, 2.0]), v, 0.0)[0], "text:", f)
