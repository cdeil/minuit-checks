#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnUserParameterState.h"
#include "Minuit2/MnStrategy.h"
#include <cstdio>
#include <cmath>
using namespace ROOT::Minuit2;
struct F : FCNBase { mutable std::vector<std::vector<double>> log;
 double operator()(std::vector<double> const&x) const override { log.push_back(x); double s=0; for(size_t i=0;i<x.size();++i) s+=std::pow(x[i]-(i+1.0),2)*(i+1)+0.1*std::pow(x[i]-(i+1.0),4); return s;}
 double Up() const override {return 1;} };
int main(){
 F f;
 { MnUserParameters p; p.Add("x",0.,0.1); p.Add("y",0.,0.1);
   MnUserParameterState st(p); st.SetPrecision(1e-6);
   MnMigrad m(f,st,MnStrategy(1)); auto a=m(0,0.1);
   printf("precision: input %g seed %g userstate %g\n", st.Precision().Eps(), a.Seed().Trafo().Precision().Eps(), a.UserState().Precision().Eps());
   auto b=a; auto n=a.States().size(); MnHesse(2)(f,b); printf("alias: states of a before %zu after hesse on copy b %zu\n", n, a.States().size());
   auto& us=a.UserState(); printf("covstatus %d\n", us.CovarianceStatus()); }
 { MnUserParameters p; p.Add("x",0.,0.1); p.Add("y",0.,0.1);
   MnMigrad m(f,MnUserParameterState(p),MnStrategy(0)); auto a=m(0,0.1);
   FunctionMinimum c(a.Seed(), std::vector<MinimumState>{a.Seed().State()}, 1., FunctionMinimum::MnAboveMaxEdm);
   printf("above max edm: valid %d edm %g\n", c.IsValid(), c.Edm()); MnHesse(1)(f,c); printf("after hesse at start point: valid %d aboveMax %d edm %g\n", c.IsValid(), c.IsAboveMaxEdm(), c.Edm()); }
 // index mixup: fixed parameter first, flat function so that sag==0 forces step growth
 { struct G: FCNBase { mutable double maxy=0; double operator()(std::vector<double> const&x) const override { double y=x[1]; maxy=std::max(maxy,std::fabs(y)); return 0*y; } double Up() const override {return 1;}};
   for (int lim=0; lim<2; ++lim) { G g; MnUserParameters p; p.Add("a",1.,0.1); if(lim) p.SetLimits("a",0.,2.); p.Fix("a"); p.Add("y",0.,0.1);
     MnUserParameterState st(p); MnHesse(1)(g,st); printf("fixed a limits=%d: max |y| probed %g ncalls\n", lim, g.maxy);} }
}
