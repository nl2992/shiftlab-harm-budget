"""Independent recomputation of table cells from the raw run files in outputs/ (compares against paper/manuscript/tables/*.tex). Prints counts of cells compared and mismatches."""
import json,numpy as np,csv,re
from scipy.stats import spearmanr
import pathlib
ROOT=str(pathlib.Path(__file__).resolve().parents[4])+'/'
d=ROOT+'outputs/harmbudget/riskbudget/tmlr_extension/regime/'
sc=json.load(open(d+'scenarios.json')); z=np.load(d+'runs.npz',allow_pickle=True); X=z['X']; arms=list(z['arms']); fl=list(z['fields'])
A={a:i for i,a in enumerate(arms)}; F={f:i for i,f in enumerate(fl)}
J=X[:,:,:,F['J']].mean(1); jn=J[:,A['never']]; jw=J[:,A['wald_cut']]
gain=(jn-jw)/jn
R=np.array([2*s['k']+s['h'] for s in sc])
over={a:(X[:,:,A[a],F['sup_harm']]>R[:,None]+1e-9).sum(1) for a in arms}
print('runs/arm',X.shape[0]*X.shape[1],' full over',over['full'].sum(),' paced over',over['paced'].sum(),' wald over',over['wald_cut'].sum(),'in',(over['wald_cut']>0).sum(),'scenarios')
e1=np.array([s['exp']=='E1' for s in sc]); x=np.array([s['x'] for s in sc])
g5=gain>=0.05
sel=g5&e1
print('E1 scenarios',e1.sum(),'gainful (>=5%) among them',sel.sum(),'| all gainful',g5.sum())
ret=lambda a:(jn-J[:,A[a]])/(jn-jw)
for a in ['paced','full']:
    r=ret(a)
    print(a,'spearman x vs 1-ret over 54?',spearmanr(x[sel],(1-r)[sel]).correlation if sel.sum() else None,'n',sel.sum(),
          'median x<.5',np.median(r[sel&(x<.5)]),'median x>=.5',np.median(r[sel&(x>=.5)]))
# Table 43 by x
bad=0;n=0
for l in open(ROOT+'paper/manuscript/tables/tab_ext_regime.tex'):
    p=[t.strip() for t in l.replace('\\\\','').split('&')]
    if len(p)!=10 or not re.match(r'^[\d.]+$',p[0]): continue
    xv=float(p[0]); m=sel&np.isclose(x,xv)
    cl=lambda s: float(s.replace('\\ensuremath{-}','-'))
    fr,pr=ret('full'),ret('paced')
    exp=[m.sum(),np.median(fr[m]),np.median(pr[m]),np.median(np.maximum(fr,pr)[m]) ,
         np.mean([ (X[i,:,A['full'],F['frac_time_deployed']]).mean() for i in np.where(m)[0]]),np.mean([ (X[i,:,A['paced'],F['frac_time_deployed']]).mean() for i in np.where(m)[0]]),
         np.mean([X[i,:,A['full'],F['n_queries']].mean() for i in np.where(m)[0]]),np.mean([X[i,:,A['paced'],F['n_queries']].mean() for i in np.where(m)[0]])]
    got=[int(p[1])]+[cl(t) for t in (p[2],p[3],p[4])]+[cl(p[6]),cl(p[7]),cl(p[8]),cl(p[9])]
    for gv,ev,nm in zip(got,exp,['n','full','paced','best','tdfull','tdpaced','lfull','lpaced']):
        n+=1
        tol=0.006 if nm not in('n','lfull','lpaced') else 0.6
        if abs(gv-ev)>tol: bad+=1; print('MISMATCH x=',xv,nm,gv,round(float(ev),3))
print('Table43 compared cells',n,'bad',bad)
