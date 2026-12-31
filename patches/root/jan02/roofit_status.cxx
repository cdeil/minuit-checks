// Return values of RooMinimizer when all, some or none of the function values are invalid.
#include <RooFitResult.h>
#include <RooFormulaVar.h>
#include <RooHelpers.h>
#include <RooMinimizer.h>
#include <RooMsgService.h>
#include <RooRealVar.h>
#include <cstdio>
#include <memory>
#include <string>
int main(int argc, char **)
{
   const bool fixedOnly = argc > 1; // no free parameter
   RooMsgService::instance().setGlobalKillBelow(RooFit::FATAL);
   const char *names[] = {"all valid", "half invalid", "all invalid"};
   for (std::string type : {"Minuit2", "Minuit"})
      for (int s : {0, 1, 2})
         for (int k = 0; k < 3; ++k)
            for (bool wall : {true, false})
               {
                  const bool fixed = fixedOnly;
                  RooRealVar x("x", "x", 0.4, -3., 3.), edge("edge", "edge", k == 0 ? 20. : k == 1 ? 0.5 : -20.);
                  edge.setConstant(true);
                  x.setConstant(fixed);
                  RooFormulaVar f("f", "x*x + 0*sqrt(edge - x)", {x, edge});
                  RooMinimizer m(f);
                  m.setMinimizerType(type);
                  m.setPrintLevel(-1);
                  m.setPrintEvalErrors(-1);
                  m.setStrategy(s);
                  m.setEvalErrorWall(wall);
                  const int a = m.migrad(), b = m.hesse(), c = m.minos(), d = m.minimize(type.c_str(), "Minimize");
                  std::unique_ptr<RooFitResult> r{m.save()};
                  std::printf("%-8s strategy %d %-13s wall %d fixed %d  migrad %d hesse %d minos %d minimize %d saved %d covQual %d\n",
                              type.c_str(), s, names[k], wall, fixed, a, b, c, d, r->status(), r->covQual());
               }
}
