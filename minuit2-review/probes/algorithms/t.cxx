#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinimize.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnContours.h"
#include "Minuit2/ContoursError.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/Minuit2Minimizer.h"
#include "Math/Functor.h"
#include "Minuit2/FCNBase.h"
#include <iostream>
#include <cstring>
using namespace ROOT::Minuit2;
#define P(x) std::cout << "  " #x " = " << (x) << "\n"
struct F : FCNBase {
  mutable unsigned calls=0; double up=1; int mode=0; bool an=false;
  double operator()(std::vector<double> const&p) const override { ++calls;
    if(mode==0){double s=0; for(size_t i=0;i+1<p.size();i++) s+=100*std::pow(p[i+1]-p[i]*p[i],2)+std::pow(1-p[i],2); if(p.size()==1) s=std::pow(p[0]-1,2); return s;}
    double s=0; for(size_t i=0;i<p.size();i++) s+=(i+1)*std::pow(p[i]-1,2); return s; }
  double Up() const override {return up;} void SetErrorDef(double u) override {up=u;}
  bool HasGradient() const override {return an;} bool HasHessian() const override {return an;}
  std::vector<double> Gradient(std::vector<double> const&p) const override { std::vector<double> g; for(size_t i=0;i<p.size();i++) g.push_back(2*(i+1)*(p[i]-1)); return g;}
  std::vector<double> Hessian(std::vector<double> const&p) const override { size_t n=p.size(); std::vector<double> h(n*n,0.); for(size_t i=0;i<n;i++) h[i*n+i]=2*(i+1); return h;}
};
MnUserParameterState st(int n,double x0=-1.2){MnUserParameterState s; for(int i=0;i<n;i++) s.Add("p"+std::to_string(i),x0,0.1); return s;}
void show(const char*t,FunctionMinimum const&m){std::cout<<"  "<<t<<": valid="<<m.IsValid()<<" calllimit="<<m.HasReachedCallLimit()<<" aboveEdm="<<m.IsAboveMaxEdm()<<" edm="<<m.Edm()<<" fval="<<m.Fval()<<" nfcn="<<m.NFcn()<<" errstatus="<<m.Error().GetStatus()<<" hesseFailed="<<m.HesseFailed()<<"\n";}
int main(int argc,char**argv){
 int only=argc>1?atoi(argv[1]):0;
 auto T=[&](int k,const char*n){ if(only&&only!=k) return false; std::cout<<"T"<<k<<" "<<n<<"\n"; return true;};
 if(T(1,"HESSE clears call limit / edm flags of FunctionMinimum")){ F f; for(int mf: {30,60,90}){auto m=MnMigrad(f,st(2),MnStrategy(0))(mf); show("migrad",m); MnHesse(1)(f,m,1000); show("+hesse",m);} }
 if(T(2,"HESSE call budget includes earlier calls")){ F f; auto m=MnMigrad(f,st(2),MnStrategy(1))(); show("migrad",m); unsigned c=f.calls; MnHesse(1)(f,m,100); P(f.calls-c); show("+hesse(100)",m);
   F g; g.mode=1; auto s=MnHesse(1)(g,st(2),0); P(s.NFcn()); P(g.calls);
   F h; auto m2=MnMigrad(h,st(2),MnStrategy(1))(); for(int i=0;i<30;i++){ c=h.calls; MnHesse(1)(h,m2); if(m2.Error().HasReachedCallLimit()||!m2.IsValid()){std::cout<<"  default-maxcalls hesse #"<<i+1<<" fails after "<<h.calls-c<<" own calls\n"; show("",m2);break;} } }
 if(T(3,"FunctionMinimum copies share data")){ F f; f.mode=1; auto a=MnMigrad(f,st(2),MnStrategy(0))(); auto b=a; std::cout<<"  a errors "<<a.UserState().Error(0)<<" up "<<a.Up()<<" n "<<a.States().size()<<"\n"; b.SetErrorDef(4); MnHesse(1)(f,b); std::cout<<"  a errors "<<a.UserState().Error(0)<<" up "<<a.Up()<<" n "<<a.States().size()<<"\n"; }
 if(T(4,"analytical HESSE on user state away from minimum")){ F f; f.mode=1; f.an=true; auto s=MnHesse(1)(f,st(2)); P(s.Edm()); P(s.NFcn()); P(f.calls); P(s.CovarianceStatus()); F g; g.mode=1; auto s2=MnHesse(1)(g,st(2)); P(s2.Edm()); P(s2.CovarianceStatus()); }
 if(T(5,"no free parameters")){ F f; f.mode=1; auto s=st(2); s.Fix(0u); s.Fix(1u); MnMigrad m(f,s); auto r=m(); P(f.calls); P(m.NumOfCalls()); P(r.Fval()); P(m.State().Fval()); P(r.UserState().Fval()); }
 if(T(6,"seed HESSE ignores maxfcn")){ F f; auto m=MnMigrad(f,st(10),MnStrategy(2))(50); P(f.calls); show("migrad(50)",m); }
 if(T(7,"MnMinimize on call limit")){ F f; auto m=MnMigrad(f,st(2),MnStrategy(1))(60); show("migrad",m); F g; auto k=MnMinimize(g,st(2),MnStrategy(1))(60); show("minimize",k); P(g.calls); }
 if(T(8,"errordef changed in fcn only, then HESSE / user state")){ F f; f.mode=1; auto m=MnMigrad(f,st(2),MnStrategy(1))(); P(m.UserState().Error(0)); f.up=4; MnHesse(1)(f,m); P(m.Up()); P(m.UserState().Error(0)); P(MnHesse(1)(f,m.UserState()).Error(0)); }
 // Minuit2Minimizer
 int flip=0; unsigned nc=0; double maxd=0;
 auto fun=[&](const double*p){++nc; double x=p[0]-1,y=p[1]-2; maxd=std::max(maxd,std::abs(x)); if(flip==1) return x*x+y*y+4*x*y; if(flip==2) return x*x; return x*x+y*y+0.5*x*y;};
 ROOT::Math::Functor fn(fun,2);
 auto mk=[&](Minuit2Minimizer&m){flip=0; m.SetFunction(fn); m.SetVariable(0,"x",0,0.1); m.SetVariable(1,"y",0,0.1); m.SetErrorDef(1);};
 if(T(9,"Minuit2Minimizer: contour at 2 sigma, restore errordef, Hesse")){ Minuit2Minimizer m; mk(m); m.Minimize(); P(m.Errors()[0]); double x[20],y[20]; unsigned n=10; m.SetErrorDef(4); P(m.Contour(0,1,n,x,y)); P(m.Errors()[0]); m.SetErrorDef(1); m.Hesse(); P(m.Errors()[0]); P(m.ErrorDef()); }
 if(T(10,"hstatus after HesseFailed; cov status mismatch")){ {Minuit2Minimizer m; mk(m); m.Minimize(); P(m.Status()); flip=2; P(m.Hesse()); P(m.Status());} 
   {Minuit2Minimizer m; mk(m); m.Minimize(); m.SetStrategy(3); flip=1; P(m.Hesse()); P(m.Status()); P(m.CovMatrixStatus()); P(m.State().CovarianceStatus()); } }
 if(T(11,"precision set after Minimize")){ for(double pr: {-1.,1e-4}) { Minuit2Minimizer m; mk(m); m.Minimize(); m.SetPrecision(pr); maxd=0; m.Hesse(); std::cout<<"  existing minimum: precision "<<pr<<" max step "<<maxd<<"\n"; }
   for(double pr: {-1.,1e-4}) { Minuit2Minimizer m; mk(m); m.SetVariableValue(0,1); m.SetVariableValue(1,2); m.SetPrecision(pr); maxd=0; m.Hesse(); std::cout<<"  no minimum: precision "<<pr<<" max step "<<maxd<<"\n"; } }
 if(T(12,"Hesse ignores changed state")){ Minuit2Minimizer m; mk(m); m.Minimize(); m.SetVariableValue(0,5); m.FixVariable(1); m.Hesse(); P(m.X()[0]); P(m.State().Value(0)); P(m.IsFixedVariable(1)); }
 if(T(13,"Contour print level")){ Minuit2Minimizer m; mk(m); m.Minimize(); MnPrint::SetGlobalLevel(3); m.SetPrintLevel(0); double x[20],y[20]; unsigned n=4; std::cout<<"  -- contour with print level 0, global level 3\n"; m.Contour(0,1,n,x,y); MnPrint::SetGlobalLevel(0); }
 if(T(14,"dangling trace object")){ Minuit2Minimizer m; mk(m); m.SetPrintLevel(100); m.Minimize(); m.SetPrintLevel(0); std::cout<<"  second minimize\n"<<std::flush; m.SetVariableValue(0,3); m.Minimize(); std::cout<<"  survived\n"; }
 if(T(15,"contour call count at limits")){ F f; f.mode=1; auto s=st(2,0.5); s.SetLimits(0u,0.,2.); s.SetLimits(1u,0.,1.2); auto m=MnMigrad(f,s,MnStrategy(1))(); unsigned c=f.calls; MnContours co(f,m,1); auto r=co.Contour(0,1,8); P(f.calls-c); P(r.NFcn()); P(r().size()); }
 if(T(17,"above max edm cleared by HESSE")){ struct A:F{double operator()(std::vector<double> const&p) const override {++calls; return std::abs(p[0]-1)+std::abs(p[1]-1)+0.1*std::abs(p[0]+p[1]);}} a; for(int k:{0,1,2}){auto m=MnMigrad(a,st(2),MnStrategy(k))(); show("migrad",m); MnHesse h(k); h(a,m,5000); show("+hesse",m);} }
 if(T(16,"repeat MnApplication after failure")){ F f; MnMigrad mi(f,st(2),MnStrategy(1)); auto m=mi(25); show("first",m); P(mi.State().IsValid()); f.mode=1; }
}
