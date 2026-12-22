#include "Minuit2/FCNBase.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnContours.h"
#include "Minuit2/ContoursError.h"
#include "Minuit2/MnScan.h"
#include "Minuit2/MnPosDef.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnUserParameterState.h"
#include "Minuit2/MnStrategy.h"
#include <cstdio>
#include <functional>
#include <random>
#include <string>
using namespace ROOT::Minuit2;
using V = std::vector<double>;
struct F : FCNBase {
  std::function<double(const V&)> f; std::function<V(const V&)> g, h; mutable int n = 0; GradientParameterSpace sp = GradientParameterSpace::External;
  F(decltype(f) f_, decltype(g) g_ = {}, decltype(h) h_ = {}) : f(f_), g(g_), h(h_) {}
  double operator()(const V& x) const override { ++n; return f(x); }
  double Up() const override { return 1.; }
  bool HasGradient() const override { return bool(g); }
  V Gradient(const V& x) const override { return g(x); }
  bool HasHessian() const override { return bool(h); }
  V Hessian(const V& x) const override { return h(x); }
  GradientParameterSpace gradParameterSpace() const override { return sp; }
};
int main() {
  MnPrint::SetGlobalLevel(-1);
  { puts("P1 validity lost");
    MinimumParameters p(MnAlgebraicVector(1), 0.); MnAlgebraicSymMatrix m(1); m(0,0)=1;
    MinimumState st(p, MinimumError(m, MinimumError::MnHesseFailed), FunctionGradient(1), 0., 1);
    MnUserParameters u; u.Add("x", 0, 1); MnUserParameterState s(st, 1., MnUserTransformation(u.Trafo()));
    MinimumState inv(1); MnUserParameterState s2(inv, 1., u.Trafo());
    printf("  MinimumState valid %d -> user state valid %d; default-invalid %d -> %d\n", st.IsValid(), s.IsValid(), inv.IsValid(), s2.IsValid());
    F flat([](const V&){return 3.;}); MnUserParameterState us(u); auto r = MnHesse()(flat, us);
    printf("  MnHesse(flat fcn, user state): IsValid %d HasCov %d status %d\n", r.IsValid(), r.HasCovariance(), r.CovarianceStatus()); }
  { puts("P2 covariance status stale");
    F f([](const V& x){return x[0]*x[0]+x[1]*x[1];}); MnUserParameters u; u.Add("x",1,.1); u.Add("y",1,.1);
    auto s = MnMigrad(f,u)().UserState(); printf("  after fit: has %d status %d\n", s.HasCovariance(), s.CovarianceStatus());
    s.SetLimits(0u,-5,5); printf("  after SetLimits: has %d status %d\n", s.HasCovariance(), s.CovarianceStatus()); }
  { puts("P3 SetValue on limited parameter leaves internal covariance");
    F f([](const V& x){return (x[0]-2)*(x[0]-2)*100;}); MnUserParameters u; u.Add("x",1.5,.1,0,4);
    auto s = MnMigrad(f,u)().UserState(); auto show=[&](const char*t){ double d=s.Trafo().DInt2Ext(0,s.IntParameters()[0]); printf("  %s: has %d ext var %g, 2*J^2*int var %g\n",t,s.HasCovariance(),s.Covariance()(0,0),2*d*d*s.IntCovariance()(0,0));};
    show("after fit"); s.SetValue(0u,3.9); show("after SetValue(3.9)"); }
  { puts("P4 HESSE from user state, analytic vs numeric, off minimum");
    auto fn=[](const V& x){return (x[0]-1)*(x[0]-1);};
    F a(fn,[](const V& x){return V{2*(x[0]-1)};},[](const V&){return V{2.};}); F b(fn);
    MnUserParameters u; u.Add("x",3,.1); MnUserParameterState s(u);
    auto ra=MnHesse()(a,s); auto rb=MnHesse()(b,s);
    printf("  analytic: edm %g nfcn %d (called %d) | numeric: edm %g nfcn %d (called %d)\n", ra.Edm(), ra.NFcn(), a.n, rb.Edm(), rb.NFcn(), b.n); }
  { puts("P5 HESSE on FunctionMinimum clears failure flags");
    F f([](const V& x){return 100*pow(x[1]-x[0]*x[0],2)+pow(1-x[0],2);}); MnUserParameters u; u.Add("x",-1.2,.1); u.Add("y",1,.1);
    for (int mx : {30,40,50,60}) { auto m=MnMigrad(f,u)(mx); bool l=m.HasReachedCallLimit(), v=m.IsValid(), e=m.IsAboveMaxEdm(); double e0=m.Edm(); MnHesse()(f,m);
    printf("  maxfcn %d before: valid %d limit %d above %d edm %g | after: valid %d limit %d above %d edm %g fval %g\n",mx,v,l,e,e0,m.IsValid(),m.HasReachedCallLimit(),m.IsAboveMaxEdm(),m.Edm(),m.Fval()); }
    auto m=MnMigrad(f,u)(); MnHesse()(f,m,1); printf("  HESSE with 1 call: valid %d, Error().HasReachedCallLimit %d, min.HasReachedCallLimit %d, IsAboveMaxEdm %d\n",m.IsValid(),m.Error().HasReachedCallLimit(),m.HasReachedCallLimit(),m.IsAboveMaxEdm()); }
  { puts("P6 copies of FunctionMinimum are aliases");
    F f([](const V& x){return x[0]*x[0];}); MnUserParameters u; u.Add("x",1,.1); auto m=MnMigrad(f,u)(); auto c=m; c.SetErrorDef(4.);
    printf("  original Up after SetErrorDef(4) on copy: %g, error %g\n", m.Up(), m.UserState().Error(0u)); }
  { puts("P8 duplicate names via SetName");
    F f([](const V& x){return pow(x[0]-1,2)+pow((x.size()>1?x[1]:0)-2,2);}); MnUserParameters u; u.Add("x",0,.1); u.Add("y",0,.1); u.SetName(1,"x");
    auto m=MnMigrad(f,u)(); printf("  parameters in: 2, internal %d, user state %zu, value0 %g\n",m.State().size(),m.UserState().MinuitParameters().size(),m.UserState().Value(0u)); }
  { puts("P9 contour call count");
    for (double L : {2.,.8}) { F f([](const V& x){double z=x[2]-x[0]; return x[0]*x[0]+x[1]*x[1]+z*z;}); MnUserParameters u; u.Add("x",.1,.1,-L,L); u.Add("y",.1,.1,-L,L); u.Add("z",.1,.1);
      auto m=MnMigrad(f,u)(); f.n=0; MnContours c(f,m); auto r=c.Contour(0,1,20); printf("  box %g: points %zu reported %u, called %d\n",L,r().size(),r.NFcn(),f.n);} }
  { puts("P10 MnScan::Scan and P13 zero free parameters: NumOfCalls");
    F f([](const V& x){return x[0]*x[0];}); MnUserParameters u; u.Add("x",1,.1); MnScan sc(f,u); sc.Scan(0); printf("  Scan: NumOfCalls %u called %d\n",sc.NumOfCalls(),f.n);
    u.Fix(0); f.n=0; MnMigrad mg(f,u); auto m=mg(); printf("  MnMigrad, 0 free: NumOfCalls %u min.NFcn %d called %d Edm %g fval %g\n",mg.NumOfCalls(),m.NFcn(),f.n,m.Edm(),m.Fval()); }
  { puts("P12 HessianForcePosDef=0, analytic vs numeric at a saddle");
    auto fn=[](const V& x){return x[0]*x[0]-x[1]*x[1];}; F a(fn,[](const V& x){return V{2*x[0],-2*x[1]};},[](const V&){return V{2,0,0,-2};}); F b(fn);
    MnUserParameters u; u.Add("x",.5,.1); u.Add("y",.5,.1); MnUserParameterState s(u); MnStrategy st(1); st.SetHessianForcePosDef(0);
    auto ra=MnHesse(st)(a,s), rb=MnHesse(st)(b,s); for(auto*r:{&ra,&rb}){printf("  %s: has %d status %d",r==&ra?"analytic":"numeric",r->HasCovariance(),r->CovarianceStatus()); if(r->Covariance().Nrow()==2)printf(" cov %g %g",r->Covariance()(0,0),r->Covariance()(1,1)); puts("");} }
  { puts("P14 Release of a constant parameter in MnUserParameters");
    MnUserParameters u; u.Add("c",1.); u.Add("x",1,.1); printf("  free %u",u.VariableParameters()); u.Release(0); printf(" -> after Release(const) %u, IsConst %d\n",u.VariableParameters(),u.Parameter(0).IsConst()); }
  { puts("P18 NFcn when EDM becomes NaN");
    int bad=0,tot=0,ex=0,er=0,ek=0; for(int k=5;k<60;k++){ int cnt=0; F f([&](const V& x){ return ++cnt>k? std::nan(""): 100*pow(x[1]-x[0]*x[0],2)+pow(1-x[0],2);}); MnUserParameters u; u.Add("x",-1.2,.1); u.Add("y",1,.1); MnStrategy s0(0); auto m=MnMigrad(f,u,s0)(); tot++; if(m.NFcn()!=f.n){ if(!bad){ex=f.n;er=m.NFcn();ek=k;} bad++; } }
    printf("  %d of %d fits misreport; first: NaN after call %d, reported %d, called %d\n",bad,tot,ek,er,ex); }
  { puts("P23 MnPosDef washes failure status for n>1");
    MnAlgebraicSymMatrix a(1),b(2); a(0,0)=1; b(0,0)=b(1,1)=1; MnMachinePrecision pr; auto x=MnPosDef()(MinimumError(a,MinimumError::MnHesseFailed),pr), y=MnPosDef()(MinimumError(b,MinimumError::MnHesseFailed),pr);
    printf("  1x1: HesseFailed %d; 2x2: HesseFailed %d IsPosDef %d\n",x.HesseFailed(),y.HesseFailed(),y.IsPosDef()); }
  { puts("P24 Hessian() returns nothing although HasHessian()");
    F f([](const V& x){return pow(x[0]-1,2)*100;},[](const V& x){return V{200*(x[0]-1)};},[](const V&){return V{};}); MnUserParameters u; u.Add("x",3,.1); for(int s:{0,1,2}){auto m=MnMigrad(f,u,MnStrategy(s))(); printf("  strategy %d: valid %d x %g err %g accurate %d\n",s,m.IsValid(),m.UserState().Value(0u),m.UserState().Error(0u),m.HasAccurateCovar());} }
  { puts("P30 internal coordinates folded but covariance not");
    std::mt19937 g(1); std::uniform_real_distribution<> U(0,1); int neg=0,bad=0,shown=0;
    for(int k=0;k<4000;k++){ bool two=k%2; double t=.2+3*U(g), st=.05+3.8*U(g); 
      F f([&](const V& x){double a=x[0]-t,b=x[1]-a; return a*a*4+b*b;}); MnUserParameters u; if(two)u.Add("x",st,.5,0,4);else u.Add("x",st,.5,0,1e9),u.RemoveLimits(0),u.SetLowerLimit(0,0); u.Add("y",0,.5);
      auto m=MnMigrad(f,u)(); if(!m.IsValid())continue; const auto&s=m.UserState(); if(!s.HasCovariance())continue; double u0=m.State().Vec()(0), u1=s.IntParameters()[0];
      if(fabs(u0-u1)>1e-3){ neg++; double ce=s.Covariance()(0,1), ci=s.IntCovariance()(0,1); if(ce*ci<0){bad++; if(shown++<3) printf("  %s start %.3f target %.3f: fit u=%.4f, state u=%.4f, ext cov(x,y)=%.4f, int cov(u,y)=%.4f\n",two?"[0,4]":"x>=0",st,t,u0,u1,ce,ci);
          if(shown<=3){ F f2=f; f2.n=0; MnMigrad m2(f2,s); auto r=m2(); F f3=f; f3.n=0; MnUserParameterState cl(s.Parameters()); auto r2=MnMigrad(f3,cl)(); 
            MnUserParameterState sv(s); sv.SetValue(0u,s.Value(0u)+.5); sv.SetValue(1u,s.Value(1u)+.5);
            auto r3=MnMigrad(f3,sv)(); printf("     refit from state: valid %d nfcn %d edm %g; moved and refit nfcn %d valid %d\n",r.IsValid(),r.NFcn(),r.Edm(),r3.NFcn(),r3.IsValid()); } } } }
    printf("  %d of 4000 fits end on another branch, %d of them with opposite sign of the correlation\n",neg,bad); }
}
