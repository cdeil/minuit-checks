#define main main_unused
#include "probe.cpp"
#undef main
int main(){ MnPrint::SetGlobalLevel(-1);
 auto fn=[](const V& x){return x[0]*x[0]+x[1]*x[1]+3*x[0]*x[1];}; F a(fn,[](const V& x){return V{2*x[0]+3*x[1],2*x[1]+3*x[0]};},[](const V&){return V{2,3,3,2};}); F b(fn);
 for(int z:{1,0}) for(F*f:{&a,&b}){ MnStrategy st(1); st.SetHessianForcePosDef(z); MnUserParameters u; u.Add("x",0,.1); u.Add("y",0,.1); auto r=MnHesse(st)(*f,MnUserParameterState(u)); printf("force %d %s has %d status %d\n",z,f==&a?"analytic":"numeric",r.HasCovariance(),r.CovarianceStatus()); }
 // full covariance then Fix
 MnUserParameters u; u.Add("c",1.); u.Add("x",1,.1); u.Add("y",1,.1); MnUserCovariance C(3); C(0,0)=100;C(1,1)=4;C(2,2)=9; MnUserParameterState s(u,C); s.Fix(1u); printf("full 3x3, fix x: ext cov is %ux%u, (0,0)=%g for %u free\n",s.Covariance().Nrow(),s.Covariance().Nrow(),s.Covariance()(0,0),s.VariableParameters());
 // saddle: does MIGRAD/HESSE accept a maximum in y
 F m([](const V& x){return x[0]*x[0]+std::cos(x[1]);}); MnUserParameters w; w.Add("x",1,.1); w.Add("y",0,.1); auto r=MnMigrad(m,w)(); printf("migrad x^2+cos(y) from y=0: valid %d accurate %d y %g\n",r.IsValid(),r.HasAccurateCovar(),r.UserState().Value(1u));
}
