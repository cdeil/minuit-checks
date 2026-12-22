from iminuit import Minuit
from math import exp
f=lambda x,y:(x*x-1)**2*exp(.5*x)+y*y
for st in (0,1):
  for s in (-1,-1.001,-.95):
    m=Minuit(f,x=1.1,y=.5); m.errordef=1; m.strategy=st; m.migrad(); m.hesse(); e=m.errors["x"]
    m.values["x"]=s; m.migrad(); a=(round(m.values["x"],5),round(m.errors["x"],4),m.accurate); m.hesse(); print(st,s,round(e,4),a,"hesse:",round(m.errors["x"],4))
