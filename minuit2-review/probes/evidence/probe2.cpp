#define main main_unused
#include "probe.cpp"
#undef main
#include "Minuit2/ExternalInternalGradientCalculator.h"
struct G : F { using F::F; V GradientWithPrevResult(V const& p,double*,double*,double*,double) const override { printf("  internal-space gradient called with %zu values\n",p.size()); return g(p);} };
int main(int c,char**){
  MnPrint::SetGlobalLevel(-1);
  if(c==1){
  puts("P12b saddle, default strategies");
  auto fn=[](const V& x){return x[0]*x[0]-x[1]*x[1];}; F a(fn,[](const V& x){return V{2*x[0],-2*x[1]};},[](const V&){return V{2,0,0,-2};}); F b(fn);
  for(int k:{0,1,2,3}){ MnUserParameters u; u.Add("x",0,.1); u.Add("y",0,.1); MnUserParameterState s(u); for(F*f:{&a,&b}){auto r=MnHesse(MnStrategy(k))(*f,s); printf("  strategy %d %s: has %d status %d err %g %g\n",k,f==&a?"analytic":"numeric",r.HasCovariance(),r.CovarianceStatus(),r.Error(0u),r.Error(1u));} }
  for(int k:{0,1,2}){ F q([](const V&x){return x[0]*x[0]+x[1]*x[1]+3*x[0]*x[1];}); MnUserParameters u; u.Add("x",0,.1); u.Add("y",0,.1); MnUserParameterState s(u); auto r=MnHesse(MnStrategy(k))(q,s); printf("  correlated saddle, strategy %d: has %d status %d\n",k,r.HasCovariance(),r.CovarianceStatus()); }
  puts("P30b refit seeded with folded state");
  std::mt19937 g(2); std::uniform_real_distribution<> U(0,1); long nf=0,nc=0,ns=0; int cnt=0,fv=0,cv=0;
  for(int k=0;k<20000;k++){ double t=.5+3*U(g), st=.05+3.8*U(g), rho=.98; F f([&](const V& x){double p=(x[0]-t)/.2,q=(x[1]-1)/.3; return (p*p+q*q-2*rho*p*q)/(1-rho*rho);}); MnUserParameters u; u.Add("x",st,.1,0,4); u.Add("y",0,.1);
    auto m=MnMigrad(f,u)(); if(!m.IsValid()||!m.UserState().HasCovariance())continue; const auto&s=m.UserState(); if(s.Covariance()(0,1)*s.IntCovariance()(0,1)>=0)continue; cnt++;
    MnUserParameterState a1(s), a2(s.Parameters(),s.Covariance()), a3(s.Parameters()); 
    auto run=[&](MnUserParameterState z,long&N,int&v){ MnUserCovariance cc=z.HasCovariance()?z.Covariance():MnUserCovariance(); z.SetValue(0u,s.Value(0u)*.97); z.SetValue(1u,s.Value(1u)+.2); f.n=0; auto r=MnMigrad(f,z)(); N+=f.n; v+=r.IsValid();}; int d=0;
    run(a1,nf,fv); run(a2,nc,cv); run(a3,ns,d); }
  printf("  %d fits with a folded parameter; refit: calls %ld valid %d (as is), %ld valid %d (sign corrected), %ld (no covariance)\n",cnt,nf,fv,nc,cv,ns);
  } else {
  puts("P7 internal gradient with a fixed first parameter");
  G f([](const V& x){return pow(x[0]-1,2)+pow(x[1]-2,2);},[](const V& x){return x.size()==2?V{2*(x[0]-1),2*(x[1]-2)}:V{0,2*(x[0]-2)};}); f.sp=GradientParameterSpace::Internal;
  MnUserParameters u; u.Add("a",1,.1); u.Add("b",0,.1); u.Fix(0); auto m=MnMigrad(f,u)(); printf("  valid %d b %g\n",m.IsValid(),m.UserState().Value(1u)); }
}
