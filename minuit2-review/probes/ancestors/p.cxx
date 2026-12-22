#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnSimplex.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnUserParameterState.h"
#include "Minuit2/MnPrint.h"
#include <cstdio>
using namespace ROOT::Minuit2;
struct F:FCNBase{ double up=1; double operator()(std::vector<double> const&p)const override{ double a=p[0]-1,b=p[1]-2; return a*a+b*b+1.8*a*b;} double Up()const override{return up;} };
struct R:FCNBase{ double operator()(std::vector<double> const&p)const override{ double a=1-p[0],b=p[1]-p[0]*p[0]; return a*a+100*b*b;} double Up()const override{return 1;} };
struct W:FCNBase{ double operator()(std::vector<double> const&p)const override{ double q=p[0]*p[0]-1; return q*q*std::exp(.5*p[0])+p[1]*p[1];} double Up()const override{return 1;} };
void show(const char*l,const MnUserParameterState&s){ printf("%-34s valid=%d hasCov=%d covStatus=%2d fval=%.4g edm=%.3g nfcn=%u x=%.4g+-%.4g y=%.4g+-%.4g cov.n=%u\n",l,s.IsValid(),s.HasCovariance(),s.CovarianceStatus(),s.Fval(),s.Edm(),s.NFcn(),s.Value(0u),s.Error(0u),s.Value(1u),s.Error(1u),s.Covariance().Nrow());}
int main(){ MnPrint::SetGlobalLevel(0); F f; MnUserParameters u; u.Add("x",0,.1);u.Add("y",0,.1);
 MnMigrad m(f,u,MnStrategy(1)); auto min=m(); MnHesse()(f,min); auto s=min.UserState(); show("after MIGRAD+HESSE",s);
 {auto t=s; t.SetValue(0,50.); show("SetValue(x,50)",t);}
 {auto t=s; t.SetLimits(0,-10,10); show("SetLimits(x)",t);}
 {auto t=s; t.Fix(0); show("Fix(x)",t); printf("   cov(y,y)=%g -> err should be %g\n",t.Covariance()(0,0),std::sqrt(t.Covariance()(0,0))); t.Release(0); show("Release(x)",t);}
 {auto t=min; auto before=t.UserState(); t.SetErrorDef(4); show("SetErrorDef(4) min.UserState",t.UserState()); show("   earlier copy",before); show("   MnMigrad.State()",m.State()); printf("   fcn.Up=%g\n",f.Up());}
 {auto t=min; auto u2=min; u2.SetErrorDef(9); printf("copy shares: t.Up=%g after u2.SetErrorDef(9)\n",t.Up()); u2.SetErrorDef(1);}
 {MnSimplex sx(f,u); auto sm=sx(); printf("simplex valid=%d hasCov=%d\n",sm.IsValid(),sm.HasCovariance()); auto e=MnMinos(f,sm).Minos(0); printf("  MINOS after SIMPLEX valid=%d lo=%g up=%g (expect -+%g)\n",e.IsValid(),e.Lower(),e.Upper(),s.Error(0u));}
 {R r; MnUserParameters q;q.Add("x",-1.2,.1);q.Add("y",1.,.1); MnMigrad mm(r,q); auto b=mm(40); printf("rosen limit 40: valid=%d calllimit=%d abovemax=%d edm=%g fval=%g\n",b.IsValid(),b.HasReachedCallLimit(),b.IsAboveMaxEdm(),b.Edm(),b.Fval()); MnHesse()(r,b); printf("  after HESSE  : valid=%d calllimit=%d abovemax=%d edm=%g fval=%g\n",b.IsValid(),b.HasReachedCallLimit(),b.IsAboveMaxEdm(),b.Edm(),b.Fval());}
 for(int st=0;st<3;++st){W w; MnUserParameters q;q.Add("x",1.1,.1);q.Add("y",.5,.1); MnMigrad mm(w,q,MnStrategy(st)); auto a=mm(); MnHesse()(w,a); mm.State()=a.UserState(); show("WELL +1",mm.State()); mm.State().SetValue(0u,-1.); auto b=mm(); show("SetValue(x,-1); migrad again",b.UserState()); printf("  valid=%d accurate=%d dcovar=%g strategy=%d\n",b.IsValid(),b.HasAccurateCovar(),b.Error().Dcovar(),st);}
 {MnUserParameterState t(u); t.SetPrecision(1e-6); MnMigrad mm(f,t); auto b=mm(); printf("precision in=%g out=%g\n",t.Precision().Eps(),b.UserState().Precision().Eps());}
}
