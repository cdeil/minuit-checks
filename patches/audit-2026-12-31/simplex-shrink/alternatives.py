from pathlib import Path

src = Path("build/SimplexBuilder.cxx").read_text()


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"expected unique text: {old}")
    return text.replace(old, new)


def cap_after_shrink(text):
    text = replace_once(
        text,
        "   int niterations = 0;",
        """   int niterations = 0;
   bool didShrink = false;
   auto ranOutAfterShrink = [&] { return didShrink && mfcn.NumOfCalls() >= maxfcn; };""",
    )
    text = replace_once(
        text,
        "            simplex = SimplexParameters(simpl, high, low);",
        """            simplex = SimplexParameters(simpl, high, low);
            didShrink = true;""",
    )
    text = replace_once(
        text,
        "         double ystst = mfcnCaller(pstst);",
        """         if (ranOutAfterShrink())
            break;
         double ystst = mfcnCaller(pstst);""",
    )
    text = replace_once(
        text,
        "      MnAlgebraicVector pstst = gamma * pstar + (1. - gamma) * pbar;",
        """      if (ranOutAfterShrink()) {
         simplex.Update(ystar, pstar);
         break;
      }
      MnAlgebraicVector pstst = gamma * pstar + (1. - gamma) * pbar;""",
    )
    text = replace_once(
        text,
        "      MnAlgebraicVector prho = rho * pbar + (1. - rho) * simplex(jh).second;",
        """      if (ranOutAfterShrink()) {
         if (ystst < ystar)
            simplex.Update(ystst, pstst);
         else
            simplex.Update(ystar, pstar);
         break;
      }
      MnAlgebraicVector prho = rho * pbar + (1. - rho) * simplex(jh).second;""",
    )
    text = replace_once(
        text,
        "      if (ystar > simplex(jh).first) {",
        """      if (ystar > simplex(jh).first) {
         if (ranOutAfterShrink())
            break;""",
    )
    text = replace_once(
        text,
        "   double ybar = mfcnCaller(pbar);",
        "   double ybar = ranOutAfterShrink() ? amin : mfcnCaller(pbar);",
    )
    return replace_once(
        text,
        "   if (mfcn.NumOfCalls() > maxfcn) {",
        "   if (mfcn.NumOfCalls() > maxfcn || (ranOutAfterShrink() && simplex.Edm() > minedm)) {",
    )


def retain_centroid(text):
    text = replace_once(
        text,
        "            const auto &best = simplex(jl);",
        """            if (n > 1) {
               if (maxfcn - mfcn.NumOfCalls() <= n + 1)
                  break;
               const double fbar = mfcnCaller(pbar);
               if (fbar < amin) {
                  simplex.Update(fbar, pbar);
                  continue;
               }
            }
            const auto &best = simplex(jl);""",
    )
    return text


Path("build/capped.cxx").write_text(cap_after_shrink(src))
Path("build/centroid.cxx").write_text(retain_centroid(src))
