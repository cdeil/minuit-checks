import iminuit, sys
from iminuit import Minuit
print(iminuit.__version__, iminuit.__file__)
f=lambda x,y:(x*x-1)**2*(1+.5*x)+y*y
for st in (0,1,2):
    m=Minuit(f,x=1.1,y=.5); m.errordef=1; m.strategy=st; m.migrad(); m.hesse(); e0=m.errors["x"]
    m.values["x"]=-1.; m.migrad(); a=(m.values["x"],m.errors["x"],m.accurate,m.fmin.is_valid); m.hesse(); print(st,"at +1:",round(e0,4),"after set -1 + migrad:",a,"hesse:",round(m.errors["x"],4))
g=lambda x,y:(x-1)**2+(y-2)**2+1.8*(x-1)*(y-2)
m=Minuit(g,x=0,y=0);m.errordef=1;m.migrad();m.hesse();print("before fix",m.errors["y"]);m.fixed["x"]=True;print("after fix",m.errors["y"],"cov",m.covariance); m.values["y"]=50; print("accurate after set:",m.accurate, m.valid)
