from iminuit import Minuit
f=lambda x,y:(x*x-1)**2*(1+.5*x)+y*y
for st in (0,1):
  for s in (-1,-1.001,-.99,-.95,-.9,-.8,-1.2):
    m=Minuit(f,x=1.1,y=.5); m.errordef=1; m.strategy=st; m.migrad(); m.hesse()
    m.values["x"]=s; m.migrad(); a=(round(m.values["x"],5),round(m.errors["x"],4),m.accurate); m.hesse(); print(st,s,a,"hesse:",round(m.errors["x"],4))
