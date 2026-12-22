#include "Minuit2/MnUserParameterState.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinimumSeed.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnStrategy.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/FCNBase.h"
#include <iostream>
#include <functional>
using namespace ROOT::Minuit2; using std::cout;
struct F: FCNBase{ std::function<double(std::vector<double> const&)> f; double up; F(decltype(f) g,double u=1):f(g),up(u){} double operator()(std::vector<double> const&x)const override{return f(x);} double Up()const override{return up;} };
FunctionMinimum Make(const MnUserParameterState&s,double fval,double edm,double up,unsigned nfcn=0){
 auto&tr=s.Trafo(); unsigned n=s.VariableParameters(); MnAlgebraicVector x(s.IntParameters()),dx(n);
 MinimumError err(n);
 if(s.HasCovariance()){ MnAlgebraicSymMatrix v(n); for(unsigned i=0;i<n;i++)for(unsigned j=0;j<=i;j++) v(i,j)=s.Covariance()(i,j)/(2*up)/tr.DInt2Ext(i,x(i))/tr.DInt2Ext(j,x(j)); err=MinimumError(v,1.); for(unsigned i=0;i<n;i++)dx(i)=std::sqrt(2*up*v(i,i)); }
 else for(unsigned i=0;i<n;i++) dx(i)=s.Error(tr.ExtOfInt(i))/std::fabs(tr.DInt2Ext(i,x(i)));
 return FunctionMinimum(MinimumSeed(MinimumState(MinimumParameters(x,dx,fval),err,FunctionGradient(n),edm,nfcn),tr),up);
}
int main(){ MnPrint::SetGlobalLevel(0);
 for(double up:{1.,.5}){ F q([](auto&x){return std::pow(x[0]-1,2)/4+std::pow(x[2]-2,2)*100+x[0]*x[2]*x[2]*0.5+x[1];},up);
 MnUserParameterState t;t.Add("a",0.,.1,-10.,10.);t.Add("fix",3.,.1);t.Fix(1);t.Add("b",0.,.1);
 MnMigrad m(q,t,MnStrategy(2)); auto ref=m(); MnHesse()(q,ref); auto pr=[&](const char*n,const FunctionMinimum&f){auto&u=f.UserState();MinosError e=MnMinos(q,f).Minos(0);cout<<n<<" valid="<<f.IsValid()<<" edm="<<f.Edm()<<" err="<<u.Error(0u)<<","<<u.Error(2u)<<" covStatus="<<u.CovarianceStatus()<<" minos "<<e.Lower()<<","<<e.Upper()<<" valid="<<e.IsValid()<<" nfcn="<<e.NFcn()<<"\n";};
 cout<<"up="<<up<<"\n"; pr("migrad+hesse",ref);
 MnUserParameterState s(ref.UserState().Parameters()); auto a=Make(s,ref.Fval(),0.,up); pr("made, no cov",a); MnHesse()(q,a); pr("made, no cov, hesse",a);
 auto b=Make(ref.UserState(),ref.Fval(),0.,up); pr("made, with cov",b);}
}
#include "Math/Util.h"
ROOT::Math::Util::TimingScope::TimingScope(std::function<void(std::string const &)> p, std::string const &m):fBegin{std::chrono::steady_clock::now()},fPrinter{p},fMessage{m}{}
ROOT::Math::Util::TimingScope::~TimingScope(){}
