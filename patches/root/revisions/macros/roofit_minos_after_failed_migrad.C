// MIGRAD, HESSE and MINOS in a row, as fitTo(..., Minos(true)) runs them, for a function on which MIGRAD ends
// above the maximum EDM.
void roofit_minos_after_failed_migrad()
{
   RooMsgService::instance().setGlobalKillBelow(RooFit::ERROR);
   for (double eps : {1., 1e-2, 1e-3, 1e-4, 1e-5}) {
      RooRealVar x("x", "x", -1.2, -10, 10);
      RooRealVar y("y", "y", 1., -10, 10);
      x.setError(0.1);
      y.setError(0.1);
      RooFormulaVar fcn("fcn", "(x-1)*(x-1)+(y-2)*(y-2)+1e-5*floor(1e6*x)*1e-1", RooArgList(x, y));
      RooMinimizer m(fcn);
      m.setPrintLevel(-1);
      m.setErrorLevel(1.);
      m.setEps(eps);
      const int migrad = m.migrad();
      const int hesse = m.hesse();
      const int minos = m.minos();
      std::unique_ptr<RooFitResult> r{m.save()};
      std::printf("eps %g: migrad %d, hesse %d, minos %d, covQual %d, x = %.5f +%.5f %.5f (asym errors %s)\n", eps, migrad, hesse, minos,
                  r->covQual(), x.getVal(), x.getErrorHi(), x.getErrorLo(), x.hasAsymError() ? "set" : "not set");
   }
}
