#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnPrint.h>
#include <iostream>
#include <cstdlib>
#include <limits>
using namespace ROOT::Minuit2;
struct F : FCNBase { double cut=0.4; mutable int n=0; double Up() const override {return 1;}
 double operator()(const std::vector<double>&x) const override { if(++n>3000){std::cout<<" LOOP";throw 1;} return (x[0]-1)*(x[0]-1);}
 bool HasGradient() const override {return true;} bool HasHessian() const override {return true;}
 std::vector<double> Gradient(const std::vector<double>&x) const override {return {x[0]>cut? std::numeric_limits<double>::quiet_NaN():2*(x[0]-1)};}
 std::vector<double> Hessian(const std::vector<double>&) const override {return {2};}};
int main(int c,char**){ MnPrint::SetGlobalLevel(c>1?3:-1); for(int s:{0,1,2}) for(double x:{0.,0.3}){F f; MnUserParameterState st; st.Add("x",x,0.1); std::cout<<s<<" "<<x; try{auto m=MnMigrad(f,st,MnStrategy(s))(200); std::cout<<" calls "<<f.n<<" nfcn "<<m.NFcn()<<" valid "<<m.IsValid()<<" limit "<<m.HasReachedCallLimit()<<" x "<<m.UserState().Value(0u);}catch(int){} std::cout<<"\n";}}
