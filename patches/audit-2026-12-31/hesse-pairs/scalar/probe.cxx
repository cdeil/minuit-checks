#include <Minuit2/FCNBase.h>
#include <Minuit2/MnHesse.h>
#include <Minuit2/MnPrint.h>
#include <Minuit2/MnUserParameterState.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <vector>

// The exact minimum of all seven costs is z=0 with f''(0) = 2.
// With Up=1, sigma in the x coordinate is exactly scale.
using namespace ROOT::Minuit2;
struct Model final : FCNBase {
   int kind;
   double scale, shape, center, offset;
   mutable std::vector<double> samples;
   Model(int m,double s,double a,double c,double o) : kind(m),scale(s),shape(a),center(c),offset(o) {}
   double Up() const override { return 1.; }
   double operator()(const std::vector<double>& x) const override {
      double z = (x[0] - center)/scale;
      samples.push_back(z);
      double t = z/shape;
      double y = z*z;
      switch(kind) {
      case 1: y *= 1.+t*t; break;
      case 2: y *= 2./(1.+std::hypot(1.,t)); break;
      case 3: y = std::log1p(t*t)*shape*shape; break;
      case 4: y = std::pow(2.*shape*std::sin(t/2.),2); break;
      case 5: y = 2.*shape*shape*(std::expm1(t)-t); break;
      case 6: y = 2.*shape*shape*(std::abs(t)+std::log1p(std::exp(-2.*std::abs(t)))-std::log(2.)); break;
      }
      return y+offset;
   }
};
int main(int argc,char **argv) {
   long target = argc>1 ? std::atol(argv[1]):-1;
   MnPrint::SetGlobalLevel(argc>2 ? 3:-1);
   std::cout << std::setprecision(16) << "id model scale shape center offset bound step strategy ratio status valid calls repeated\n";
   int id=-1;
   for (int kind=0;kind<7;++kind)
   for (double scale : {1.e-5,0.03,1.,1.e3,1.e6})
   for (double shape : {0.01,0.1,1.,10.})
   for (double center : {0.,1.,100.,1.e5})
   for (double offset : {0.,1.,1.e3,1.e5,1.e7,1.e9,1.e11})
   for (int bound : {0,1,2})
   for (double step : {0.01,0.1,1.,10.,100.,1.e3})
   for (int strategy : {0,1,2}) {
      if (kind==0 && shape!=1.) continue;
      ++id;
      if (target>=0 && id!=target) continue;
      Model f(kind,scale,shape,center*scale,offset);
      MnUserParameterState p;
      p.Add("u",f.center,step*scale);
      if (bound==1) p.SetLowerLimit(0,(center-10.)*scale);
      if (bound==2) p.SetLimits(0,(center-5.)*scale,(center+7.)*scale);
      auto out=MnHesse{MnStrategy{static_cast<unsigned>(strategy)}}(f,p);
      double ratio=out.HasCovariance()?std::sqrt(out.Covariance()(0,0))/scale:NAN;
      bool duplicate=false;
      const auto &s=f.samples;
      for (std::size_t i=2;i+2<s.size();++i)
         if (s[i]==s.front() && s[i-2]==s[i+1] && s[i-1]==s[i+2] && s[i-2]!=s[i-1]) duplicate=true;
      std::cout << id << ' ' << kind << ' ' << scale << ' ' << shape << ' ' << center << ' ' << offset << ' ' << bound << ' '
                << step << ' ' << strategy << ' ' << ratio << ' ' <<out.CovarianceStatus() << ' ' <<out.IsValid() << ' '
                <<s.size()<< ' ' << duplicate<<'\n';
      if (target>=0) {
         for (double z : s) std::cerr << std::setprecision(17)<<z<<'\n';
         return 0;
      }
   }
}
