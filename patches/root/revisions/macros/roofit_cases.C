// RooFit cases named in the reviews: a parameter with a range and the value NaN, a fit without floating
// parameters, and fitTo with Minos(true).
void roofit_cases()
{
   using namespace RooFit;
   RooMsgService::instance().setGlobalKillBelow(RooFit::ERROR);
   RooRealVar x("x", "x", -10, 10);
   RooRealVar mean("mean", "mean", 1, -5, 5);
   RooRealVar sigma("sigma", "sigma", 2, 0.5, 6);
   RooGaussian gauss("gauss", "gauss", x, mean, sigma);
   RooRandom::randomGenerator()->SetSeed(4);
   std::unique_ptr<RooDataSet> data{gauss.generate(x, 2000)};

   {
      mean.setVal(std::numeric_limits<double>::quiet_NaN());
      sigma.setVal(2);
      std::unique_ptr<RooFitResult> r{gauss.fitTo(*data, Save(), PrintLevel(-1))};
      std::printf("NaN start: status %d, covQual %d, mean %.4f, sigma %.4f\n", r->status(), r->covQual(), mean.getVal(), sigma.getVal());
   }
   {
      mean.setVal(1);
      sigma.setVal(2);
      mean.setConstant(true);
      sigma.setConstant(true);
      std::unique_ptr<RooFitResult> r{gauss.fitTo(*data, Save(), PrintLevel(-1))};
      if (r)
         std::printf("no floating parameters: status %d, covQual %d, edm %g\n", r->status(), r->covQual(), r->edm());
      else
         std::printf("no floating parameters: fitTo returns no result\n");
      std::unique_ptr<RooAbsReal> nll{gauss.createNLL(*data)};
      RooMinimizer m(*nll);
      m.setPrintLevel(-1);
      const int s1 = m.migrad();
      const int s2 = m.hesse();
      std::printf("no floating parameters, RooMinimizer: migrad %d, hesse %d\n", s1, s2);
      mean.setConstant(false);
      sigma.setConstant(false);
   }
   {
      mean.setVal(1);
      sigma.setVal(2);
      std::unique_ptr<RooFitResult> r{gauss.fitTo(*data, Save(), PrintLevel(-1), Minos(true))};
      std::printf("Minos(true): status %d, covQual %d, mean %.5f +%.5f %.5f, sigma %.5f +%.5f %.5f\n", r->status(), r->covQual(),
                  mean.getVal(), mean.getErrorHi(), mean.getErrorLo(), sigma.getVal(), sigma.getErrorHi(), sigma.getErrorLo());
   }
}
