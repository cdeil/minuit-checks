#include "Minuit2/MinosError.h"
#include <unistd.h>
#include <string>
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/FCNBase.h"
#include <cstdlib>
using namespace ROOT::Minuit2;
struct F:FCNBase{double operator()(std::vector<double>const&x)const override{double s=0;for(size_t i=0;i+1<x.size();i++)s+=100*std::pow(x[i+1]-x[i]*x[i],2)+std::pow(1-x[i],2);return s;}double Up()const override{return 1;}};
int main(){F f;for(int k=0;k<20;k++){MnUserParameterState s;s.Add("a",-1.2,.1);s.Add("b",1.,.1,-3.,3.);s.Add("c",1.,.1);MnMigrad m(f,s,MnStrategy(2));auto r=m();MnHesse()(f,r);MnMinos(f,r).Minos(0);}
system(("leaks "+std::to_string(getpid())+" | grep 'leaks for'").c_str());}
#include "Math/Util.h"
ROOT::Math::Util::TimingScope::TimingScope(std::function<void(std::string const &)> p, std::string const &m):fBegin{std::chrono::steady_clock::now()},fPrinter{p},fMessage{m}{}
ROOT::Math::Util::TimingScope::~TimingScope(){}
