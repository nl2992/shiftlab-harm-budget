"""Independent recomputation of table cells from the raw run files in outputs/ (compares against paper/manuscript/tables/*.tex). Prints counts of cells compared and mismatches."""
import json,numpy as np,re
import pathlib
ROOT=str(pathlib.Path(__file__).resolve().parents[4])+'/'
d=ROOT+'outputs/harmbudget/riskbudget/tmlr_extension/factorial/'
cs=json.load(open(d+'cells.json')); z=np.load(d+'runs.npz',allow_pickle=True); X=z['X']; arms=list(z['arms']); fl=list(z['fields'])
print(arms,fl)
J=X[:,:,:,fl.index('J')].mean(1)   # cells x arms
H=X[:,:,:,fl.index('sup_harm')]
jn,jw=J[:,arms.index('never')],J[:,arms.index('wald_cut')]
gain=(jn-jw)/jn; gf=(jn-jw)>0
ret={a:(jn-J[:,arms.index(a)])/(jn-jw) for a in ['paced','full','detpaced']}
fb=np.array([c['feedback'] for c in cs]); h=np.array([c['h'] for c in cs]); x=np.array([c['x'] for c in cs])
sel=(gain>=0.05)&(x<.5)
print('gainful x<.5 cells',sel.sum(),' all gainful',(gain>=.05).sum())
lab={'fixed':'fixed delay','dropout30':'30\\% dropout','dropout_adverse60':'adverse dropout'}
def f(v): return int(round(100*v))
bad=0;n=0
for l in open(ROOT+'paper/manuscript/tables/tab_reserve.tex'):
    p=[t.strip() for t in l.replace('\\\\','').split('&')]
    if len(p)!=7 or p[1]=='Headroom $h$': continue
    k=[k for k,v in lab.items() if v==p[0]][0]; hh=int(p[1]); m=sel&(fb==k)&(h==hh)
    pc=lambda s:int(s.replace('\\%','').replace('\\ensuremath{-}','-'))
    exp=[m.sum(),f(np.median(ret['paced'][m])),f(np.median(ret['full'][m])),f(np.median(ret['detpaced'][m])),f(np.median(ret['paced'][m]-ret['detpaced'][m]))]
    got=[int(p[2]),pc(p[3]),pc(p[4]),pc(p[5]),int(p[6].replace(' pts','').replace('+',''))]
    n+=5
    for g,e in zip(got,exp):
        if g!=e: bad+=1; print('MISMATCH',p[:2],got,exp); break
print('Table25 cells',n,'bad',bad)
print('pooled median paced',f(np.median(ret['paced'][sel])),'reserve',f(np.median(ret['detpaced'][sel])),'diff',f(np.median(ret['paced'][sel]-ret['detpaced'][sel])))
over=sum(int((H[:,:,arms.index(a)]>(10+h)[:,None]+1e-9).sum()) for a in ['full','paced','detpaced']); print('runs above R, 3 arms',over)
print('wald over (runs, cells):',int((H[:,:,arms.index('wald_cut')]>(10+h)[:,None]+1e-9).sum()),int(((H[:,:,arms.index('wald_cut')]>(10+h)[:,None]+1e-9).any(1)).sum()))
