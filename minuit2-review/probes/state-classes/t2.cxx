#include "Minuit2/MinosError.h"
#include "Minuit2/MnUserParameterState.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinimumSeed.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnStrategy.h"
#include "Minuit2/FCNBase.h"
#include "Minuit2/VariableMetricEDMEstimator.h"
#include <iostream>
#include <functional>
#include <cstdlib>
#include <string>
#include <sys/wait.h>
#include <unistd.h>
using namespace ROOT::Minuit2; using std::cout;
struct F: FCNBase{ std::function<double(std::vector<double> const&)> f; double up; F(decltype(f) g,double u=1):f(g),up(u){} double operator()(std::vector<double> const&x)const override{return f(x);} double Up()const override{return up;} };
void guard(const char*n,std::function<void()> g){cout.flush(); int p=fork(); if(!p){g();cout.flush();_exit(0);} int st; waitpid(p,&st,0); cout<<n<<": "<<(WIFSIGNALED(st)?"killed by signal "+std::to_string(WTERMSIG(st)):"exit "+std::to_string(WEXITSTATUS(st)))<<"\n";}
int main(){
 cout.precision(8);
 cout<<"-- up factor\n";
 {F q([](auto&x){return .5*(x[0]-1)*(x[0]-1)/4;},0.5); MnUserParameterState s; s.Add("a",0.,.1); MnMigrad m(q,s,MnStrategy(2)); auto r=m(); auto u=r.UserState(); MnUserParameterState v(u.Parameters(),u.Covariance()); cout<<"cov "<<u.Covariance()(0,0)<<" int from min "<<u.IntCovariance()(0,0)<<" int via AddCovariance "<<v.IntCovariance()(0,0)<<"\n";}
 cout<<"-- hesse index space: same problem, two parameter orders\n";
 for(double c:{1e-2,1e-4,1e-5}){
  double mx1=0,mx2=0;
  F f1([&](auto&x){return c*(x[0]+1.5*x[0]*x[0]*x[0]+x[0]*x[0])+0*x[1];});
  F f2([&](auto&x){return c*(x[1]+1.5*x[1]*x[1]*x[1]+x[1]*x[1])+0*x[0];});
  MnUserParameterState a,b; a.Add("lim",.3,.1,-1.,1.); a.Add("fix",0.,.1); a.Fix("fix"); b.Add("fix",0.,.1); b.Add("lim",.3,.1,-1.,1.); b.Fix("fix");
  auto ra=MnHesse()(f1,a), rb=MnHesse()(f2,b); cout<<"c="<<c<<" lim first: err="<<ra.Error("lim")<<" cov="<<ra.Covariance()(0,0)<<" nfcn="<<ra.NFcn()<<" | fixed first: err="<<rb.Error("lim")<<" cov="<<rb.Covariance()(0,0)<<" nfcn="<<rb.NFcn()<<"\n";}
 guard("assign to moved-from matrix",[]{LASymMatrix a(2),b(2);LASymMatrix c(std::move(a)); a=b; cout<<"ok "<<a(0,0)<<"\n";});
 guard("empty states vector",[]{MnUserParameterState t;t.Add("a",0.,.1); FunctionMinimum f(MinimumSeed(MinimumState(1),t.Trafo()),std::vector<MinimumState>{},1.); cout<<f.IsValid()<<"\n";});
 guard("default MinosError().Upper()",[]{MinosError e; cout<<e.Upper()<<"\n";});
 guard("unknown name",[]{MnUserParameterState t;t.Add("a",0.,.1); t.SetValue("nope",1.); cout<<"survived\n";});
 guard("IntOfExt fixed",[]{MnUserParameterState t;t.Add("a",0.,.1);t.Add("b",0.,.1);t.Fix(1); cout<<t.IntOfExt(1)<<"\n";});
 // round trip of internal value
 {MnUserParameterState t;t.Add("a",.1,.1,0.,1.); double x=.123456789; int bad=0; for(int i=0;i<1000;i++){x+=.001; double y=t.Ext2int(0,t.Int2ext(0,x)); bad+=(y!=x);} cout<<"internal->external->internal not bit-exact: "<<bad<<"/1000\n";}
 // hesse on a minimum with no gradient
 for(unsigned st:{0u,1u,2u}){F q([](auto&x){return (x[0]-1)*(x[0]-1)/9+(x[1]-2)*(x[1]-2)*100+x[0]*x[1]*0.5;}); MnUserParameterState t;t.Add("a",1.,.1);t.Add("b",2.,.1); MnAlgebraicVector v(t.IntParameters()); MinimumState ms(MinimumParameters(v,q(t.Params())),0.,1); FunctionMinimum f(MinimumSeed(ms,t.Trafo()),1.); cout<<"fm without cov/grad: valid="<<f.IsValid()<<" err0="<<f.UserState().Error(0u); MnHesse{MnStrategy(st)}(q,f); cout<<" strat "<<st<<" -> hesse err "<<f.UserState().Error(0u)<<","<<f.UserState().Error(1u)<<" nfcn "<<f.NFcn(); auto r=MnHesse{MnStrategy(st)}(q,t); cout<<" vs state overload "<<r.Error(0u)<<","<<r.Error(1u)<<" nfcn "<<r.NFcn()<<"\n";}
}
#include "Math/Util.h"
ROOT::Math::Util::TimingScope::TimingScope(std::function<void(std::string const &)> p, std::string const &m):fBegin{std::chrono::steady_clock::now()},fPrinter{p},fMessage{m}{}
ROOT::Math::Util::TimingScope::~TimingScope(){}
