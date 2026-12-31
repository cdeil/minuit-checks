#include <Minuit2/MnFunctionCross.h>
#include <Minuit2/MnCross.h>
#include <Minuit2/FCNBase.h>
#include <Minuit2/MnUserParameterState.h>
#include <Minuit2/MnStrategy.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnMinos.h>
#include <Minuit2/MinosError.h>
#include <Minuit2/FunctionMinimum.h>
#include <cstdio>
#include <cmath>
using namespace ROOT::Minuit2;
struct Huber: FCNBase{ double h; mutable bool nan=false; mutable int calls=0; bool pr=false; Huber(double h):h(h){} double Up()const override{return 1;}
 double operator()(const std::vector<double>&p)const override{++calls; if(std::isnan(p[0])) nan=true; double x=std::abs(p[0]); double v= x<=h?x*x:h*(2*x-h); if(pr)printf("  x %.17g f %.17g\n",p[0],v); return v;} };
int main(){ Huber f(0.125); f.pr=true; MnUserParameterState s; s.Add("x",0,1.); s.Fix(0u);
 std::vector<unsigned> par{0}; std::vector<double> mid{1.},dir{1.}; auto c=MnFunctionCross(f,s,0.,MnStrategy(1))(par,mid,dir,0.1,0);
 printf("cross valid %d value %.17g (x=%.17g, analytic 4.0625) nan %d calls %d nfcn %u\n",c.IsValid(),c.Value(),1+c.Value(),f.nan,f.calls,c.NFcn());
 // natural: MIGRAD+MINOS on Huber loss with k values, and Huber location fits
 int nvalid=0,nnan=0,n=0,wrong=0; for(int i=1;i<=400;++i){ Huber g(i*0.0025); MnUserParameterState t; t.Add("x",0.3,0.1); auto m=MnMigrad(g,t)(); if(!m.IsValid())continue; g.nan=false; auto e=MnMinos(g,m).Minos(0); ++n; double x=1>g.h*g.h?(1/g.h+g.h)/2:1; for(bool u:{false,true}){ bool v=u?e.UpperValid():e.LowerValid(); double r=(u?e.Upper():-e.Lower()); r+= (u?1:-1)*m.UserState().Value(0); nvalid+=v; wrong+=v&&std::abs(r/x-1)>.02;} nnan+=g.nan; }
 printf("Huber width scan: fits %d valid sides %d wrong %d fits with FCN called at NaN %d\n",n,nvalid,wrong,nnan);
}
