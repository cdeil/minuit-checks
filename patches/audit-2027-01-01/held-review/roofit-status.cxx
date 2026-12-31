#include <RooRealVar.h>
#include <RooFormulaVar.h>
#include <RooMinimizer.h>
#include <RooFitResult.h>
#include <RooAbsReal.h>
#include <RooRealProxy.h>
#include <RooMsgService.h>
#include <RooHelpers.h>
#include <RooGaussian.h>
#include <RooDataSet.h>
#include <RooGlobalFunc.h>
#include <Fit/Fitter.h>
#include <Math/Functor.h>
#include <TROOT.h>
#include <cstdio>
#include <sstream>
struct Noisy : RooAbsReal { // finite value, but every evaluation logs an error
  RooRealProxy x; 
  Noisy(const char*n, RooAbsReal&a):RooAbsReal(n,n),x("x","x",this,a){}
  Noisy(const Noisy&o,const char*n):RooAbsReal(o,n),x("x",this,o.x){}
  TObject*clone(const char*n) const override {return new Noisy(*this,n);}
  double evaluate() const override { logEvalError("warning only"); return (x-1)*(x-1); }
};
static int count(std::string const&s,const char*k){int n=0;for(size_t p=0;(p=s.find(k,p))!=std::string::npos;++p)++n;return n;}
int main(){
  { printf("--- A: new minimum found by MINOS, rerun of earlier parameter\n");
    RooRealVar a("a","a",0.3,-20,20), b("b","b",-1.,-3,3);
    RooFormulaVar f("f","2*(b*b-1)*(b*b-1)-0.5*b+0.5+a*a*exp(b)",{a,b});
    RooMinimizer m(f); m.setPrintLevel(-1); m.setErrorLevel(4.);
    m.setVerbose(false);
    int s=m.migrad(); double b0=b.getVal();
    int s2=m.minos();
    printf("migrad %d b %.4f; minos %d b %.4f a %.4f [%.5f %.5f] b [%.4f %.4f]\n",s,b0,s2,b.getVal(),a.getVal(),a.getErrorLo(),a.getErrorHi(),b.getErrorLo(),b.getErrorHi());
    RooMinimizer m2(f); m2.setPrintLevel(-1); m2.setErrorLevel(4.); m2.migrad(); m2.minos();
    printf("fresh minimizer at final minimum: a [%.5f %.5f] b [%.4f %.4f]\n",a.getErrorLo(),a.getErrorHi(),b.getErrorLo(),b.getErrorHi());
  }
  { printf("--- B: MINOS after a failed MIGRAD\n");
    for(int n:{3,6}){ 
    RooArgList l; std::vector<std::unique_ptr<RooRealVar>> v; std::string e="0";
    for(int i=0;i<n;i++){v.emplace_back(new RooRealVar(Form("p%d",i),"",0.2*i+.1,-5,5)); l.add(*v.back());}
    for(int i=0;i+1<n;i++) e+=Form("+100*pow(p%d-p%d*p%d,2)+pow(1-p%d,2)",i+1,i,i,i);
    RooFormulaVar f("f",e.c_str(),l); RooMinimizer m(f); m.setPrintLevel(-1); m.setMaxFunctionCalls(10);
    int s=m.migrad();
    std::ostringstream log; auto&svc=RooMsgService::instance(); int id=svc.addStream(RooFit::INFO,RooFit::OutputStream(log));
    fflush(stdout); fprintf(stderr,"BEGIN n=%d\n",n);
    int s2=m.minos(); fprintf(stderr,"END\n"); svc.deleteStream(id);
    printf("n %d migrad %d minos %d; 'Run again Minos' messages %d\n",n,s,s2,count(log.str(),"Run again Minos")); }
  }
  { printf("--- C: finite values with logged errors, EvalErrorWall\n");
    for(bool wall:{true,false}){ RooRealVar x("x","x",0.2,-5,5); Noisy f("f",x); RooMinimizer m(f); m.setPrintLevel(-1); m.setPrintEvalErrors(-1); m.setEvalErrorWall(wall);
      int s=m.migrad(); int h=m.hesse(); int o=m.minos(); std::unique_ptr<RooFitResult> r{m.save()};
      printf("wall %d migrad %d hesse %d minos %d x %.5f +- %.5f bad %d evals %d\n",wall,s,h,o,x.getVal(),x.getError(),r->numInvalidNLL(),m.evalCounter()); }
  }
  { printf("--- D: all invalid (NaN)\n");
    for(int strat:{0,1,2}){ RooRealVar x("x","x",0.2,-3,3), d("d","d",-20); d.setConstant(); RooFormulaVar f("f","sqrt(d+x*x)",{x,d}); RooMinimizer m(f); m.setPrintLevel(-1); m.setPrintEvalErrors(-1); m.setStrategy(strat);
      int s=m.migrad(), h=m.hesse(); std::unique_ptr<RooFitResult> r{m.save()}; printf("strat %d migrad %d hesse %d status %d covQual %d\n",strat,s,h,r->status(),r->covQual()); d.setVal(1); int s2=m.migrad(); printf("   then valid: %d x %.4f\n",s2,x.getVal()); }
  }
  { printf("--- E: MINOS repeated at another error level\n");
    RooRealVar x("x","x",0.1,-10,10); RooFormulaVar f("f","x*x",{x}); RooMinimizer m(f); m.setPrintLevel(-1);
    for(double l:{1.,4.}){m.setErrorLevel(l); if(l==1)m.migrad(); m.minos(); printf("level %g error %.4f %.4f\n",l,x.getErrorLo(),x.getErrorHi());}
    m.setErrorLevel(4.); x.setVal(3); m.migrad(); std::unique_ptr<RooFitResult> r{m.save()}; auto&p=static_cast<RooRealVar&>(r->floatParsFinal()[0]);
    printf("after new migrad: hasAsym %d %.4f %.4f\n",p.hasAsymError(),p.getErrorLo(),p.getErrorHi());
  }
  { printf("--- F: ROOT::Fit::Fitter MINOS after a failed fit\n");
    ROOT::Math::Functor f([](const double*x){double s=0;for(int i=0;i<4;i++){double a=x[i+1]-x[i]*x[i],b=1-x[i];s+=100*a*a+b*b;}return s;},5);
    ROOT::Fit::Fitter fit; double p0[5]={.1,.2,.3,.4,.5}; fit.Config().SetMinimizer("Minuit2"); fit.Config().MinimizerOptions().SetMaxFunctionCalls(20); fit.Config().MinimizerOptions().SetPrintLevel(-1);
    bool ok=fit.FitFCN(f,p0,0,false); fprintf(stderr,"BEGIN F\n"); bool mi=fit.CalculateMinosErrors(); fprintf(stderr,"END\n"); printf("fit %d minos %d\n",ok,mi); }
}
