"""Reproduce the student diet analysis from the original CSV/XLSX. See README.md."""
from pathlib import Path
import argparse, itertools, json
import numpy as np
import pandas as pd

VIEWS = {
    'Food': ['Vegetables','Fruit','Pulses','Meat','Fish','Ready meals','Sweet foods'],
    'Kitchen': ['Skills','Equipment','Cooking rating'],
    'Purchasing': ['Ethics','Natural content','Price','Organic','Local'],
}
BASE = {'Food':'Vegetables','Kitchen':'Skills','Purchasing':'Ethics'}
MEASURES = ['PANDiet','sPNNS (XLSX)','GHGE intensity','GHGE daily','Living alone (%)','Price','Environment knowledge','Scholarship (%)']
def load_data(path):
    """Load and align the two survey files; return the feature frame and audit."""
    a=pd.read_excel(path/'Student_cluster_data_OSF_VF.xlsx')
    b=pd.read_csv(path/'open_data_behavioural_determinants_VF.csv',sep=';')
    assert len(a)==len(b) and a.ID.is_unique and a.ID.notna().all()
    # Both files are supplied in respondent order. Check shared fields before binding.
    shared=list(a.columns.intersection(b.columns).drop('Age'))
    for c in shared: assert a[c].equals(b[c]), f'Alignment mismatch in {c}'
    assert np.array_equal(a['Energy intake (kcal/day)'], b['Energy intake (kcal)'])
    d=pd.DataFrame({'ID':a.ID})
    for name,group in [('Vegetables','Vegetables'),('Fruit','Fruits'),('Pulses','Pulses'),('Fish','Fish and seafood'),('Ready meals','Ready-to-eat meals'),('Sweet foods','Sweet products')]:
        d[name]=a[group+' (g/2000 kcal)']
    d['Meat']=sum(a[x+' (g/2000 kcal)'] for x in ['Red meat','Pork','Processed meat and offal'])
    for name,c in {'Skills':'Cooking skills score','Equipment':'Availability of cooking equipement (/24)','Cooking rating':'Perception of the act of cooking (/10)','Ethics':'Ethical concerns food choice motive (/4)','Natural content':'Natural content food choice motive (/4)','Price':'Price food choice motive (/4)','Environment knowledge':'Environmental knowledge score (/16)'}.items(): d[name]=b[c]
    for name,c in {'Organic':'Organic score','Local':'Local score','PANDiet':'PANDiet','sPNNS (XLSX)':'sPNNS-GS2','GHGE intensity':'GHGE (kg eCO2/2000 kcal)','GHGE daily':'GHGE (kg eCO2/day)','Energy':'Energy intake (kcal/day)'}.items(): d[name]=a[c]
    d['Living alone (%)']=100*(b.Living_condition=='Alone')
    d['Scholarship (%)']=100*(a['Scholarship status']=='Scholarship')
    d['Flagged']=(a['Under-reporters']=='Yes') | (a['Over-reporters']=='Yes')
    assert np.isfinite(d.to_numpy(dtype=float)).all()
    audit={'rows':len(a),'xlsx_columns':len(a.columns),'csv_columns':len(b.columns),'raw_missing':[int(a.isna().sum().sum()),int(b.isna().sum().sum())],'shared_fields_checked':shared,'age_cross_tab':pd.crosstab(a.Age,b.Age).to_dict(),'score_disagreements':int((~np.isclose(a['sPNNS-GS2'],b['sPNNS-GS2 (/2000 kcal)'])).sum()),'energy_by_flag':a.groupby(['Under-reporters','Over-reporters'])['Energy intake (kcal/day)'].agg(['size','min','median','max']).reset_index().to_dict('records')}
    return d,audit

def prepare(raw,view):
    """Apply the Food-only log transform and standardize the selected features."""
    arr=np.log1p(raw) if view=='Food' else raw
    scale=arr.std(axis=0)
    assert (scale>0).all()
    return (arr-arr.mean(axis=0))/scale

def sqdist(x,y):
    """Return the pairwise squared Euclidean distances between rows of x and y."""
    return np.maximum((x*x).sum(1)[:,None]+(y*y).sum(1)[None,:]-2*x@y.T,0)

def fit(x,k,seed,starts=20):
    """Lloyd's algorithm with k-means++ starts and minimum within-cluster SSE."""
    rng=np.random.default_rng(seed); best=np.inf
    for _ in range(starts):
        idx=[rng.integers(len(x))]
        for j in range(1,k):
            w=sqdist(x,x[idx]).min(1);idx.append(rng.choice(len(x),p=w/w.sum()))
        centers=x[idx].copy(); prev=None
        for j in range(300):
            ds=sqdist(x,centers); labels=ds.argmin(1)
            if np.unique(labels).size!=k: break
            if prev is not None and np.array_equal(prev,labels):
                loss=ds.min(1).sum()
                if loss<best: best=loss; result=labels.copy()
                break
            centers=np.array([x[labels==i].mean(0) for i in range(k)]);prev=labels
    if not np.isfinite(best): raise RuntimeError('No converged start')
    return result

def ari(a,b):
    """Measure chance-adjusted agreement between two partitions of the same rows."""
    _,a=np.unique(a,return_inverse=True); _,b=np.unique(b,return_inverse=True)
    t=np.zeros((a.max()+1,b.max()+1),int);np.add.at(t,(a,b),1)
    pairs=lambda v: np.sum(v*(v-1)/2)
    s=pairs(t);sa=pairs(t.sum(0));sb=pairs(t.sum(1));e=sa*sb/pairs(np.array([len(a)]))
    den=(sa+sb)/2-e
    return (s-e)/den if den else 1.

def metrics(x,lab,D):
    """Calculate silhouette and Calinski-Harabasz scores for the given labels."""
    groups=np.unique(lab); n=len(x);k=len(groups); scores=np.zeros(n)
    for i in groups:
        a=(lab==i); m=a.sum()
        if m==1: continue
        within=D[np.ix_(a,a)].sum(1)/(m-1)
        near=np.min([D[np.ix_(a,lab==j)].mean(1) for j in groups if i!=j],axis=0)
        scores[a]=(near-within)/np.maximum(np.maximum(within,near),1e-14)
    W=sum(((x[lab==i]-x[lab==i].mean(0))**2).sum() for i in groups)
    T=((x-x.mean(0))**2).sum()
    return {'silhouette':scores.mean(),'CH':(T-W)/(k-1)/(W/(n-k)), 'smallest':int(np.bincount(lab).min())}

def main(data,out):
    """Fit the three clustering views, save diagnostics, and return the labelled frame."""
    out.mkdir(parents=True,exist_ok=True); d,audit=load_data(data)
    assignments=d[['ID','Flagged']].copy(); candidates=[]; checks=[];profiles=[]; overlaps=[]
    for view,cols in VIEWS.items():
        raw=d[cols].to_numpy(float); x=prepare(raw,view);D=np.sqrt(sqdist(x,x));np.fill_diagonal(D,0)
        bank={}
        for k in range(2,7):
            lab=fit(x,k,41); bank[k]=lab
            candidates.append({'view':view,'method':'k-means','k':k,**metrics(x,lab,D)})
        options=[r for r in candidates if r['view']==view and r['smallest']>=.05*len(d)]
        chosen=max(options,key=lambda r:r['silhouette']);k=chosen['k'];lab=bank[k]
        median=(d[BASE[view]]>d[BASE[view]].median()).to_numpy().astype(int)
        candidates.append({'view':view,'method':'median','k':2,**metrics(x,median,D)})
        # Give each group a stable, interpretable number using its anchor mean.
        order=sorted(range(k),key=lambda j:d.loc[lab==j,BASE[view]].mean())
        lab=np.array([order.index(v)+1 for v in lab]);assignments[view]=lab
        seed_agree=[ari(lab,fit(x,k,seed)) for seed in range(100,110)]
        rng=np.random.default_rng(2026);sub=[]
        for _ in range(30):
            ii=rng.choice(len(x),int(.8*len(x)),replace=False)
            sub.append(ari(lab[ii],fit(prepare(raw[ii],view),k,41)))
        keep=~d.Flagged.to_numpy()
        checks.append({'view':view,'k':k,'seed_min':min(seed_agree),'seed_median':np.median(seed_agree),'resample_q10':np.quantile(sub,.1),'resample_median':np.median(sub),'resample_q90':np.quantile(sub,.9),'unflagged_ARI':ari(lab[keep],fit(prepare(raw[keep],view),k,41)),'median_ARI':ari(lab,median),'median_threshold':d[BASE[view]].median()})
        for j in np.unique(lab):
            part=d.loc[lab==j];profiles.append({'view':view,'group':j,'n':len(part),**part[list(dict.fromkeys(cols+MEASURES))].mean().to_dict()})
    for a,b in itertools.combinations(VIEWS,2):
        t=pd.crosstab(assignments[a],assignments[b])
        t.to_csv(out/f'counts_{a}_{b}.csv')
        overlaps.append({'first':a,'second':b,'ARI':ari(assignments[a],assignments[b])})
    assignments.to_csv(out/'assignments.csv',index=False)
    for name,rows in [('models',candidates),('stability',checks),('profiles',profiles),('overlap',overlaps)]:
        pd.DataFrame(rows).to_csv(out/(name+'.csv'),index=False)
    desc=d.drop(columns=['ID','Flagged']).describe(percentiles=[.25,.5,.75]).T
    desc['zero_pct']=100*(d[desc.index]==0).mean();desc.to_csv(out/'distributions.csv')
    (out/'data_audit.json').write_text(json.dumps(audit,indent=2,ensure_ascii=False),encoding='utf-8')
    return d.merge(assignments, on=['ID', 'Flagged'], validate='one_to_one')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,default=Path(__file__).parent/'results');args=p.parse_args()
    main(args.data,args.out)
