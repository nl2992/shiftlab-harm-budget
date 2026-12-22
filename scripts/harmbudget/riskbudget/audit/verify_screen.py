"""Independent recomputation of table cells from the raw run files in outputs/ (compares against paper/manuscript/tables/*.tex). Prints counts of cells compared and mismatches."""
import json,glob,re,numpy as np
import pathlib
ROOT=str(pathlib.Path(__file__).resolve().parents[4])+'/'
O=ROOT+'outputs/harmbudget/riskbudget/screen100'; T=ROOT+'paper/manuscript/tables/'
conds=['clean','dropout_adverse','delay_adverse']
D={c:{} for c in conds}
for c in conds:
    for f in glob.glob(f'{O}/{c}/*.json'):
        d=json.load(open(f)); D[c][d['stream']]=(d['arms'],{k:np.array(v) for k,v in d['fields'].items() if k in('J','sup_harm')})
streams=sorted(D['clean']); print(len(streams),'streams')
tally={r['name']:r for r in json.load(open(O+'/tally.json'))['rows']}
def own(a): return 10+int(a.split('_h')[-1])
rec={}
for s in streams:
    arms,F=D['clean'][s]; g=lambda a:F['J'][arms.index(a)].mean()
    Jn=g('never'); best=min(g('f3_pi1_h50'),g('f3v2d_h50')); Jw=g('wald_cut')
    # S1 over all three conditions
    viol=0
    for c in conds:
        a2,F2=D[c][s]
        for a in ['f3_pi1_h14','f3v2d_h14','f3_pi1_h50','f3v2d_h50']:
            viol+=(F2['sup_harm'][a2.index(a)]>own(a)+1e-9).sum()
    rec[s]=dict(Jn=Jn,Js=best,Jw=Jw,sg=Jn-best,wg=Jn-Jw,S1=viol==0,S2=best<Jn,viol=viol)
    t=tally[s]
    for k,v in [('J_never',Jn),('J_shield_best_h50',best),('J_wald',Jw),('shield_gain_vs_never',Jn-best),('wald_gain_vs_never',Jn-Jw)]:
        assert abs(t[k]-v)<1e-6,(s,k,t[k],v)
    assert t['S2']==(best<Jn) and t['S1']==(viol==0),(s,t['S1'],viol)
print('tally rows reproduce from raw: ok')
print('S2 met',sum(r['S2'] for r in rec.values()),'S1 ok',sum(r['S1'] for r in rec.values()))
runs={a:sum(D['clean'][s][1]['J'][D['clean'][s][0].index(a)].size for s in streams)*3 for a in ['f3_pi1_h14']}; print('runs per arm over 3 conds',runs)
# compare table rows
def clean(x): return float(x.replace('\\ensuremath{-}','-').replace('$-$','-').replace('{,}','').strip())
for fn,cols in [('app_screen_supported.tex',(2,3,4,5)),('app_screen_not_supported.tex',None)]:
    n=0;bad=0
    for l in open(T+fn):
        if '&' not in l or l.startswith('Stream'): continue
        p=[x.strip() for x in l.replace('\\\\','').split('&')]; s=p[0].replace('\\_','_')
        if s not in rec: print('?',s); continue
        r=rec[s]; 
        if fn.startswith('app_screen_supported'): vals=[(p[2],r['Jn']),(p[3],r['Js']),(p[4],r['sg']),(p[5],r['wg'])]
        else: vals=[(p[3],r['Jn']),(p[4],r['Js']),(p[5],r['sg']),(p[6],r['wg'])]
        for x,e in vals:
            n+=1
            if abs(clean(x)-e)>0.06: bad+=1;print(fn,s,x,round(e,2))
        if not fn.startswith('app_screen_supported'):
            if (p[2]=='yes')!=r['S1']: bad+=1;print('S1 flag',s,p[2],r['S1'])
    print(fn,'cells',n,'bad',bad)
# Table 22 groups: pool and S2-met counts
from collections import Counter
pool=Counter(r['group'] for r in tally.values()); met=Counter(r['group'] for r in rec.items() and [tally[s] for s in rec if rec[s]['S2']])
for l in open(T+'screen_groups.tex'):
    p=[x.strip() for x in l.replace('\\\\','').split('&')]
    if len(p)>=6 and p[-1].isdigit():
        g=p[0].replace('\\_','_')
        if g=='all': print('all',p[-2],p[-1],'| raw',len(tally),sum(r['S2'] for r in rec.values()),'OK' if (str(len(tally)),str(sum(r['S2'] for r in rec.values())))==(p[-2],p[-1]) else 'MISMATCH'); continue
        print(g,p[-2],p[-1],'| raw',pool.get(g),met.get(g,0), 'OK' if (str(pool.get(g)),str(met.get(g,0)))==(p[-2],p[-1]) else 'MISMATCH')
