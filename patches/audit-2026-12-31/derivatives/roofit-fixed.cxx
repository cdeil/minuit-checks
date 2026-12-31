#include <RooAbsPdf.h>
#include <RooArgSet.h>
#include <RooDataSet.h>
#include <RooFit.h>
#include <RooFitResult.h>
#include <RooMinimizer.h>
#include <RooRealVar.h>
#include <RooWorkspace.h>

#include <cmath>
#include <iostream>
#include <memory>

// Exercise the experimental parallel gradient with a parameter that was
// floating when the minimizer was constructed and then fixed at its limit.
int main()
{
   RooWorkspace w;
   w.factory("sum::location(a[1,-5,5],b[0,0,1000000])");
   w.factory("Gaussian::model(observed[-10,10],location,sigma[1])");
   RooRealVar &observed = *w.var("observed");
   RooRealVar &a = *w.var("a");
   RooRealVar &b = *w.var("b");
   RooArgSet observables(observed);
   RooDataSet data("data", "data", observables);
   for (int i = 0; i < 10; ++i) {
      observed.setVal(-1.);
      data.add(observables);
      observed.setVal(1.);
      data.add(observables);
   }

   std::unique_ptr<RooAbsReal> nll{w.pdf("model")->createNLL(data, RooFit::ModularL(true))};
   RooMinimizer::Config config;
   config.parallelize = 1;
   RooMinimizer minimizer(*nll, config);
   b.setConstant(true);
   a.setError(0.1);
   b.setError(0.1);
   minimizer.setPrintLevel(-1);
   minimizer.setStrategy(1);
   const int status = minimizer.migrad();
   const std::unique_ptr<RooFitResult> fit(minimizer.save());
   std::cout << "status=" << status << " a=" << a.getVal() << " b=" << b.getVal()
             << " NLL=" << fit->minNll() << " EDM=" << fit->edm() << '\n';
   return status != 0 || std::abs(a.getVal()) > 1.e-3 || b.getVal() != 0.;
}
