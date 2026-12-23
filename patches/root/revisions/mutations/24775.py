H = "math/minuit2/src/MnHesse.cxx"
A = '''   if (n == 0)
      return MnUserParameterState(
         MinimumState(par, MinimumError(MnAlgebraicSymMatrix(0), 0.), FunctionGradient(0), 0., mfcn.NumOfCalls()),
         fcn.Up(), state.Trafo());
'''
B = '''   if (st.size() == 0)
      return MinimumState(st.Parameters(), MinimumError(MnAlgebraicSymMatrix(0), 0.), st.Gradient(), 0., st.NFcn());
'''
MUTATIONS = [
    ("state overload: no early return", H, A, ""),
    ("internal overload: no early return", H, B, ""),
    ("state overload: valid state without covariance (as submitted)", H, A, "   if (n == 0)\n      return MnUserParameterState(MinimumState(par, 0., mfcn.NumOfCalls()), fcn.Up(), state.Trafo());\n"),
    ("internal overload: state returned unchanged (as submitted)", H, B, "   if (st.size() == 0)\n      return st;\n"),
    ("state overload: covariance not accurate", H, "MinimumState(par, MinimumError(MnAlgebraicSymMatrix(0), 0.), FunctionGradient(0), 0., mfcn.NumOfCalls())", "MinimumState(par, MinimumError(MnAlgebraicSymMatrix(0), 1.), FunctionGradient(0), 0., mfcn.NumOfCalls())"),
    ("internal overload: covariance not accurate", H, "MinimumState(st.Parameters(), MinimumError(MnAlgebraicSymMatrix(0), 0.), st.Gradient(), 0., st.NFcn())", "MinimumState(st.Parameters(), MinimumError(MnAlgebraicSymMatrix(0), 1.), st.Gradient(), 0., st.NFcn())"),
    ("state overload: EDM is not 0", H, "FunctionGradient(0), 0., mfcn.NumOfCalls())", "FunctionGradient(0), amin, mfcn.NumOfCalls())"),
    ("internal overload: EDM of the input state", H, "st.Gradient(), 0., st.NFcn())", "st.Gradient(), st.Edm(), st.NFcn())"),
]
