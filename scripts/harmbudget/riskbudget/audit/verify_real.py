"""Independent recomputation of table cells from the raw run files in outputs/ (compares against paper/manuscript/tables/*.tex). Prints counts of cells compared and mismatches."""
import json,glob,re,numpy as np
import pathlib
ROOT=str(pathlib.Path(__file__).resolve().parents[4])+'/'
base=ROOT+'outputs/harmbudget/riskbudget/real'
T=ROOT+'paper/manuscript/tables/'
conds=['clean','dropout_adverse','delay_adverse']
data={c:{} for c in conds}   # data[c][stream] = (arms,J,H)
for c in conds:
    for f in sorted(glob.glob(f'{base}/{c}/*.json')):
        d=json.load(open(f)); data[c][d['stream']]=(d['arms'],np.array(d['fields']['J']),np.array(d['fields']['sup_harm']))
def own(a): return 10+int(a.split('_h')[-1])
def pooled(c,a,R=None):
    Js=[];n=0;tot=0
    for s,(arms,J,H) in data[c].items():
        i=arms.index(a); Js.append(J[i].mean()); r=R if R is not None else (own(a) if a.startswith(('stoploss','f3')) else 24)
        n+=(H[i]>r+1e-9).sum(); tot+=H[i].size
    return np.mean(Js),n,tot
def clean(x): return float(x.replace('$-$','-').replace('{,}','').replace('+','').strip())
bad=0;cells=0
# Table 45
lines=[l for l in open(T+'app_real_all.tex') if '&' in l and not l.startswith(' &') and 'Arm &' not in l]
name2arm={'Never switch':'never','Wald+cutoff':'wald_cut','CUSUM':'cusum','E-process gate':'gate_wald','CUSUM rollback, $\\theta=4$':'cusum_rb_h4','CUSUM rollback, $\\theta=8$':'cusum_rb_h8'}
def arm_of(n):
    if n in name2arm: return name2arm[n]
    m=re.match(r'(Stop-loss|Shield full|Shield paced|Shield blind-8), \$h=(\d+)\$',n)
    return {'Stop-loss':'stoploss_h','Shield full':'f3_pi1_h','Shield paced':'f3v2d_h','Shield blind-8':'f3v2_blind8_h'}[m.group(1)]+m.group(2)
for l in lines:
    p=[x.strip() for x in l.replace('\\\\','').split('&')]; a=arm_of(p[0])
    vn={c:pooled(c,'never')[0] for c in conds}
    for ci,c in enumerate(conds):
        J,dJ,v=p[1+3*ci],p[2+3*ci],p[3+3*ci]; Jr,n,tot=pooled(c,a)
        cells+=3
        if abs(clean(J)-Jr)>0.006: bad+=1;print('T45 J',p[0],c,J,Jr)
        if abs(clean(dJ)-(Jr-vn[c]))>0.06: bad+=1;print('T45 dJ',p[0],c,dJ,Jr-vn[c])
        if v.startswith('R24'):
            m=re.match(r'R24:(\d+), R60:(\d+)',v); n24=pooled(c,a,24)[1]; n60=pooled(c,a,60)[1]
            if (int(m.group(1)),int(m.group(2)))!=(n24,n60): bad+=1;print('T45 v',p[0],c,v,n24,n60)
        else:
            m=re.match(r'(\d+)/(\d+)',v)
            if (int(m.group(1)),int(m.group(2)))!=(n,tot): bad+=1;print('T45 v',p[0],c,v,n,tot)
print('Table45 rows',len(lines),'cells',cells,'bad',bad)
# Table 46
cells=0;b2=0
for l in open(T+'app_stream.tex'):
    if '&' not in l or l.startswith('Stream'): continue
    p=[x.strip() for x in l.replace('\\\\','').split('&')]; s=p[0].replace('\\_','_')
    if s not in data['clean']: print('unknown stream',s); continue
    arms,J,H=data['clean'][s]; g=lambda a:J[arms.index(a)].mean()
    exp=[g('never'),g('wald_cut'),g('stoploss_h50'),g('f3_pi1_h50'),g('f3v2d_h50'),g('f3_pi1_h14'),g('f3v2d_h14')]
    for x,e in zip(p[1:8],exp):
        cells+=1
        if abs(clean(x)-e)>0.006: b2+=1;print('T46',s,x,e)
print('Table46 cells',cells,'bad',b2)

# ---- Table 40 ablations and Table 41 harmful
ab={c:json.load(open(f'{ROOT}outputs/harmbudget/riskbudget/real_ablations/{c}.json')) for c in conds}
def sg(x): return clean(x)
rows=[l for l in open(T+'app_real_ablations.tex') if '&' in l and 'Condition' not in l]
cond=None;bad=0;cells=0
names=['Clean','Adverse dropout','Adverse delay']
for l in rows:
    p=[x.strip() for x in l.replace('\\\\','').split('&')]
    if p[0] in names: cond=conds[names.index(p[0])]
    if not p[1].isdigit(): continue
    h=int(p[1]); c=cond
    nev=np.mean([pooled_s[0] if False else 0 for pooled_s in [0]])
    streams=list(ab[c])
    def gain(key,arm=None):
        g=[]
        for s in streams:
            arms,J,H=data[c][s]; nv=J[arms.index('never')].mean()
            if arm: g.append(nv-J[arms.index(arm)].mean())
            else: g.append(nv-ab[c][s][key]['J'])
        return np.mean(g)
    exp=[gain(None,f'f3_pi1_h{h}'),gain(f'f3_pi1_h{h}_labelblind'),gain(f'f3_pi1_h{h}_noride'),gain(None,f'f3v2d_h{h}'),gain(f'f3v2d_h{h}_noride')]
    for x,e in zip(p[2:7],exp):
        cells+=1
        if abs(clean(x)-e)>0.06: bad+=1;print('T40',c,h,x,round(e,2))
print('Table40 cells',cells,'bad',bad, 'streams in ablation',len(streams))
rows=[l for l in open(T+'tab_harmful.tex') if '&' in l and 'Feedback' not in l and 'headroom' not in l]
cond=None;bad=0;cells=0
for l in rows:
    p=[x.strip() for x in l.replace('\\\\','').split('&')]
    if p[0]: cond={'Clean':'clean','Adverse dropout':'dropout_adverse','Adverse delay':'delay_adverse'}[p[0]]
    ref='wald_cut' if p[1].startswith('Wald') else 'never'
    for hi,h in enumerate([6,14,24,50,100]):
        d=[]
        for s in ['airlines','bank']:
            arms,J,H=data[cond][s]; d.append(J[arms.index(f'f3_pi1_h{h}')].mean()-J[arms.index(ref)].mean())
        # pooled equal weight over the two streams
        e=np.mean(d); cells+=1
        if abs(clean(p[2+hi])-e)>0.06: bad+=1;print('T41',cond,ref,h,p[2+hi],round(e,2))
print('Table41 cells',cells,'bad',bad)
