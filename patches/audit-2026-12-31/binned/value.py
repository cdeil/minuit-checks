"""Emit the independent scalar Poisson DataElement patch from the pinned ROOT source."""

import difflib
import hashlib
import subprocess
import sys


def base(name):
    return subprocess.check_output(
        ["git", "-C", sys.argv[1], "show", "5a24534344:" + name], text=True
    )


def diff(name, source):
    return "".join(
        difflib.unified_diff(
            base(name).splitlines(keepends=True),
            source.splitlines(keepends=True),
            "a/" + name,
            "b/" + name,
            n=3,
        )
    )


p = "math/mathcore/src/FitUtil.cxx"
s = base(p)
i = s.index(
    "   double nlogPdf =  fval;", s.index("double FitUtil::EvaluatePoissonBinPdf")
)
j = s.index("   if (g == nullptr)", i)
s = (
    s[:i]
    + """   // Use the same saturated-model constant as EvaluatePoissonLogL.
   double nlogPdf = fval - y;
   if (y > 0.)
      nlogPdf += y * (ROOT::Math::Util::EvalLog(y) - ROOT::Math::Util::EvalLog(fval));

"""
    + s[j:]
)
patch = diff(p, s)
p = "math/mathcore/test/testGradientFitting.cxx"
s = base(p)
i = s.index("// Test that the parameter errors of fits with and without gradient agree")
s = (
    s[:i]
    + """TEST(GradientFitting, PoissonBinContributions)
{
   ROOT::Fit::BinData data(3, 1, ROOT::Fit::BinData::kValueError);
   data.Add(0.5, 1., 1.);
   data.Add(1.5, 9., 3.);
   data.Add(2.5, 0., 1.);
   const LinearFunc model;
   const ROOT::Fit::PoissonLLGradFunction objective(data, model);
   for (double mean : {1., 5., 9.}) {
      const double p[]{mean, 0.};
      double sum = 0.;
      for (unsigned int i = 0; i < data.Size(); ++i) {
         const double y = data.Value(i);
         const double term = objective.DataElement(p, i, nullptr, nullptr, false);
         const double expected = mean - y + (y == 0. ? 0. : y * std::log(y / mean));
         EXPECT_NEAR(term, expected, 1.e-12);
         sum += term;
      }
      EXPECT_NEAR(sum, objective(p), 1.e-12);
   }
}

"""
    + s[i:]
)
patch += diff(p, s)

if (
    hashlib.sha256(patch.encode()).hexdigest()
    != "56a289a655c440978d20d7c44b6cf8d66248d783cf112b31cb188f1db278168f"
):
    raise ValueError("Check the ROOT source revision and generated patch")
sys.stdout.buffer.write(patch.encode())
