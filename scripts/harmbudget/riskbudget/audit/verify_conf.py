"""Independent recomputation of table cells from the raw run files in outputs/ (compares against paper/manuscript/tables/*.tex). Prints counts of cells compared and mismatches."""
import json,glob,re,numpy as np
import pathlib
ROOT=str(pathlib.Path(__file__).resolve().parents[4])+'/'
O=ROOT+'outputs/harmbudget/riskbudget/tmlr_extension/confirmation/'; T=ROOT+'paper/manuscript/tables/'
cm={'clean':'clean','dropout':'dropout_adverse','delay':'delay_adverse'}
files=sorted(glob.glob(O+'*__*__*.json')); print(len(files),'files')
names={}
for f in files:
    b=f.split('/')[-1][:-5]; c=b.split('__')[0]; names.setdefault(c,[]).append(b)
print({c:len(v) for c,v in names.items()})
def load(f):
    d=json.load(open(f)); return d['arms'],{k:np.array(v) for k,v in d['fields'].items()}
def stat(c,arm,h):
    ratios=[];over=0;runs=0
    for f in files:
        if f.split('/')[-1].split('__')[0]!=c: continue
        arms,F=load(f); a=arm if arm in arms else None
        if a is None: return None
        i=arms.index(a); J=F['J'][i]; Jn=F['J_never'][i] if F['J_never'].ndim>1 else F['J_never']
        R=10+h
        over+=(F['sup_harm'][i]>R+1e-9).sum(); runs+=F['sup_harm'][i].size
        jn=F['J_never'][i].mean(); 
        if jn>0: ratios.append(J.mean()/jn)
    return np.mean(ratios),over,runs
arm_of={'shield, full sampling':'full_wald_h{h}','shield, paced':'paced_wald_h{h}','worst-case reserve':'detpaced_wald_h{h}','stop-loss, told $R$':'stoploss_h{h}','stop-loss, calibrated':'stoploss_cal_h{h}','CUSUM rollback, calibrated':'cusumrb_cal_h{h}','Wald with cutoff (no budget)':'wald_cut'}
def clean(x): return float(x.replace('{,}','').strip())
bad=0;n=0
for l in open(T+'tab_ext_confirm.tex'):
    p=[x.strip() for x in l.replace('\\\\','').split('&')]
    if p[0] not in arm_of: continue
    k=0
    for c in ['clean','dropout_adverse','delay_adverse']:
        for h in [14,50]:
            a=arm_of[p[0]].format(h=h); s=stat(c,a,h)
            r,o,runs=s
            n+=2
            if abs(clean(p[1+k])-r)>0.0006: bad+=1;print('ratio',p[0],c,h,p[1+k],round(r,4))
            if int(clean(p[2+k]))!=o: bad+=1;print('over',p[0],c,h,p[2+k],o)
            k+=2
print('cells',n,'bad',bad,'runs/cell',runs)
