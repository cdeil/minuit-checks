#include <Minuit2/Minuit2Minimizer.h>
#include <Math/Functor.h>
#include <cstdio>
int main(){ int bad=0,n=0; for(int max=100;max<=160;max+=5){
 int calls=0; ROOT::Math::Functor f([&](const double*x){++calls; double s=0; for(int i=0;i<3;i++){double a=x[i+1]-x[i]*x[i],b=1-x[i]; s+=100*a*a+b*b;} return s;},4);
 ROOT::Minuit2::Minuit2Minimizer m; m.SetFunction(f); m.SetStrategy(0); m.SetValidError(true); m.SetPrintLevel(-1); m.SetMaxFunctionCalls(max);
 for(int i=0;i<4;i++) m.SetVariable(i,"p"+std::to_string(i),0.8,.1);
 bool ok=m.Minimize(); printf("max %d ok %d status %d cov %d fval %.2g calls %d reported %u\n",max,ok,m.Status(),m.CovMatrixStatus(),m.MinValue(),calls,m.NCalls()); } }
