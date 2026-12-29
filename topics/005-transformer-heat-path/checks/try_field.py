import sys,time;sys.path.insert(0,'src')
from model import *; from field import *; import field
P=Phys(); sym={'primary':{n:PH['primary'][n] for n in ALL},'secondary':{n:PH['primary'][n]*2 for n in ALL}}
# against the 3-D GetDP runs: fundamental, no magnetising current
g=Design(t_gap=.4e-3,over_gap=0); 
for nm,d in (('gap .4',Design(t_gap=.4e-3)),('inner .5',Design(t_in=.5e-3,metal='print')),('outer .8',Design(t_out=.8e-3)),('in+out+flange',Design(t_in=.5e-3,t_out=.5e-3,over_in=1.7e-3,over_out=1.7e-3,flange=1e-3,flange_len=1.,metal='print'))):
  for c,lab in ((sym,'balanced'),(PH,'real')):
    for sc in (1,.5):
      t=time.time();tot,det=added_loss(d,P,cur=c,detail=True,scale=sc)
      print(f"{nm:14s} {lab:9s} mesh {sc}: total {sum(tot.values()):.4f} W",{k:round(v,4) for k,v in tot.items()},'fund W/m',{k:round(v[0],4) for k,v in det.items()},f"{time.time()-t:.2f}s")
