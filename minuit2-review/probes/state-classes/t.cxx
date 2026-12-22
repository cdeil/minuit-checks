#include "Minuit2/MnUserParameterState.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinimumSeed.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnStrategy.h"
#include "Minuit2/FCNBase.h"
#include "Minuit2/MinosError.h"
#include <iostream>
#include <functional>
#include <type_traits>
using namespace ROOT::Minuit2; using std::cout;
struct F: FCNBase{ std::function<double(std::vector<double> const&)> f; F(decltype(f) g):f(g){} double operator()(std::vector<double> const&x)const override{return f(x);} double Up()const override{return 1;} };
void show(const char*t,const MnUserParameterState&s){cout<<t<<": valid="<<s.IsValid()<<" hasCov="<<s.HasCovariance()<<" covStatus="<<s.CovarianceStatus()<<" cov.Nrow="<<s.Covariance().Nrow()<<" nvar="<<s.VariableParameters()<<" fval="<<s.Fval()<<" edm="<<s.Edm()<<"\n";}
int main(){
 F quad([](auto&x){return (x[0]-1)*(x[0]-1)+(x[1]-2)*(x[1]-2)+x[0]*x[1]*0.5;});
 MnUserParameterState s; s.Add("a",0.,.1); s.Add("b",0.,.1);
 MnMigrad m(quad,s,MnStrategy(1)); auto fm=m(); MnHesse()(quad,fm);
 cout<<"-- 1 stale status\n"; show("after hesse",fm.UserState());
 {auto t=fm.UserState(); t.SetLimits(0,-5.,5.); show("SetLimits",t);}
 {auto t=fm.UserState(); t.Add("c",1.,.1); show("Add",t);}
 {auto t=fm.UserState(); t.Fix(0); show("Fix",t); cout<<" err(1)="<<t.Error(1)<<" sqrt(cov)="<<std::sqrt(t.Covariance()(0,0))<<"\n"; t.Release(0); show("Fix+Release",t); }
 {auto t=fm.UserState(); t.SetValue(0u,100.); show("SetValue",t);}
 cout<<"-- 2 out-of-limit fixed value\n";
 {MnUserParameterState t; t.Add("a",0.5,.1,0.,1.); t.Add("b",0.,.1); t.Fix(0); t.SetValue(0u,5.); double seen=-1; F g([&](auto&x){seen=x[0];return x[1]*x[1];});
  MnMigrad mm(g,t); auto r=mm(); cout<<"Value(0)="<<r.UserState().Value(0u)<<" FCN saw "<<seen<<"\n";}
 cout<<"-- 3 SetLimits external vs internal\n";
 {MnUserParameterState t; t.Add("a",5.,.1); t.SetLimits(0,0.,1.); cout<<"Value="<<t.Value(0u)<<" Int2ext(int)="<<t.Int2ext(0,t.IntParameters()[0])<<"\n";}
 cout<<"-- 4 validity of state built from invalid MinimumState\n";
 {MnUserParameterState t; t.Add("a",0.,.1); t.Add("b",0.,.1); F g([](auto&x){return x[0]*x[0];});
  MnAlgebraicVector v(2); MinimumState bad(MinimumParameters(v,0.),MinimumError(MnAlgebraicSymMatrix(2),MinimumError::MnHesseFailed),FunctionGradient(2),0.,1);
  FunctionMinimum f(MinimumSeed(bad,t.Trafo()),1.); cout<<"State().IsValid="<<bad.IsValid()<<" fm.IsValid="<<f.IsValid()<<" "; show("user",f.UserState());
  MinimumState none(0.,1.,3); cout<<"no-params MinimumState valid="<<none.IsValid()<<" seed valid="<<MinimumSeed(bad,t.Trafo()).IsValid()<<"\n";
  for(auto st:{MinimumError::MnUnset,MinimumError::MnPosDef,MinimumError::MnMadePosDef,MinimumError::MnNotPosDef,MinimumError::MnHesseFailed,MinimumError::MnInvertFailed,MinimumError::MnReachedCallLimit}){
   MnAlgebraicSymMatrix I(2); I(0,0)=I(1,1)=1; MinimumState x(MinimumParameters(v,0.),MinimumError(I,st),FunctionGradient(2),0.,1); FunctionMinimum q(MinimumSeed(x,t.Trafo()),1.); auto&u=q.UserState();
   cout<<"status "<<st<<": err.valid="<<q.Error().IsValid()<<" fm.valid="<<q.IsValid()<<" fm.HesseFailed="<<q.HesseFailed()<<" fm.HasCov="<<q.HasCovariance()<<" fm.HasValidCov="<<q.HasValidCovariance()<<" | user valid="<<u.IsValid()<<" hasCov="<<u.HasCovariance()<<" covStatus="<<u.CovarianceStatus()<<"\n";}
 }
 cout<<"-- 5 MnHesse clears failure\n";
 {MnUserParameterState t; t.Add("a",0.,.1); t.Add("b",0.,.1); MnMigrad mm(quad,t); auto r=mm(3); cout<<"migrad(3): valid="<<r.IsValid()<<" callLimit="<<r.HasReachedCallLimit()<<" edm="<<r.Edm(); auto copy=r; MnHesse()(quad,r); cout<<" -> after hesse valid="<<r.IsValid()<<" callLimit="<<r.HasReachedCallLimit()<<" edm="<<r.Edm()<<" aboveMax="<<r.IsAboveMaxEdm()<<"\n";
  cout<<" copy taken before hesse has "<<copy.States().size()<<" states, valid="<<copy.IsValid()<<"\n";}
 cout<<"-- 6 Fix last free param with covariance\n";
 {auto t=fm.UserState(); t.Fix(0); t.Fix(1); show("all fixed",t);}
 cout<<"-- 7 swapped limits\n";
 {MnUserParameterState t; t.Add("a",5.,.1); t.SetLimits(0,10.,0.); cout<<"limits "<<t.Parameter(0).LowerLimit()<<","<<t.Parameter(0).UpperLimit()<<" Value="<<t.Value(0u)<<" int2ext="<<t.Int2ext(0,t.IntParameters()[0])<<"\n";}
 cout<<"-- 8 redefinition as const / duplicate name\n";
 {MnUserParameterState t; t.Add("a",5.,.1); t.Add("a",7.); cout<<"const="<<t.Parameter(0).IsConst()<<"\n"; t.Add("b",1.,.1); t.SetName(1,"a"); cout<<"Index(a)="<<t.Index("a")<<" names "<<t.GetName(0)<<t.GetName(1)<<"\n";
  t.Add("lim",1.,.1,0.,2.); t.Add("lim",1.,.1); cout<<"re-Add without limits keeps limits="<<t.Parameter(2).HasLimits()<<"\n";}
 cout<<"-- 9 AddCovariance with fixed par, full size\n";
 {MnUserParameterState t; for(auto n:{"a","b","c"})t.Add(n,1.,.1); t.Fix(0); MnUserCovariance c(3); c(0,0)=1;c(1,1)=4;c(2,2)=9; t.AddCovariance(c); show("cov3",t); cout<<" IntCov diag*2 = "<<2*t.IntCovariance()(0,0)<<","<<2*t.IntCovariance()(1,1)<<" (free b=4,c=9)\n"; cout<<" Error(1)="<<t.Error(1)<<"\n";}
 cout<<"-- 10 copies/moves\n"; 
 cout<<"nothrow move: LAVector "<<std::is_nothrow_move_constructible_v<LAVector><<" LASym "<<std::is_nothrow_move_constructible_v<LASymMatrix><<" MnUserParameterState "<<std::is_nothrow_move_constructible_v<MnUserParameterState><<" MnUserTransformation "<<std::is_nothrow_move_constructible_v<MnUserTransformation><<" MinuitParameter "<<std::is_nothrow_move_constructible_v<MinuitParameter><<" MnCross "<<std::is_nothrow_move_constructible_v<MnCross><<" MnUserCovariance "<<std::is_nothrow_move_constructible_v<MnUserCovariance><<"\n";
 cout<<"implicit unsigned-> MinimumError "<<std::is_convertible_v<unsigned,MinimumError><<" MinimumState "<<std::is_convertible_v<unsigned,MinimumState><<" LAVector "<<std::is_convertible_v<unsigned,LAVector><<" MnUserCovariance "<<std::is_convertible_v<unsigned,MnUserCovariance><<" MnCross "<<std::is_convertible_v<unsigned,MnCross><<" double->MnUserCovariance "<<std::is_convertible_v<double,MnUserCovariance><<"\n";
 cout<<"sizeof MnUserParameterState "<<sizeof(MnUserParameterState)<<"\n";
 {LAVector a(3),b(2); try{a=b;}catch(std::exception&e){cout<<"assign smaller: "<<e.what()<<"\n";}}
 {LASymMatrix a(2),b(2); LASymMatrix c(std::move(a)); cout<<"moved-from size="<<a.size()<<" data="<<(void*)a.Data()<<"\n";}
 cout<<"-- 11 all fixed -> Migrad\n";
 {MnUserParameterState t; t.Add("a",0.,.1); t.Fix(0); F g([](auto&x){return x[0];}); MnMigrad mm(g,t); auto r=mm(); show("npar0",r.UserState()); cout<<"fm.valid "<<r.IsValid()<<" HasCovariance "<<r.HasCovariance()<<"\n";}
}

#include "Math/Util.h"
ROOT::Math::Util::TimingScope::TimingScope(std::function<void(std::string const &)> p, std::string const &m):fBegin{std::chrono::steady_clock::now()},fPrinter{p},fMessage{m}{}
ROOT::Math::Util::TimingScope::~TimingScope(){}
