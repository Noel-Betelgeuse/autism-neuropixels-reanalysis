"""Prespecified sensitivity estimands for the previously selected MOs2/3 endpoint."""
import warnings
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.formula.api import mixedlm, ols


def run(root,out,subjects):
    col='High gamma_absolute_uv2'
    f=pd.read_csv(out/'animals_with_provenance.csv')
    d=f[f.subregion.eq('MOs2/3')&f.genotype.notna()].copy()
    levels=['WT','Fmr1','Cntnap2','Shank3B']
    groups=[d.loc[d.genotype==g,col].values for g in levels]
    # Animal label exchangeability is a sensitivity assumption in this observational comparison.
    ranks=stats.rankdata(np.concatenate(groups)); n=len(ranks)
    sizes=np.array(list(map(len,groups))); starts=np.r_[0,sizes.cumsum()[:-1]]
    def h(x):return 12/(n*(n+1))*np.sum(np.add.reduceat(x,starts,axis=-1)**2/sizes,axis=-1)-3*(n+1)
    rng=np.random.default_rng(20261130);observed=h(ranks);hits=0
    for _ in range(100):
        samples=ranks[rng.random((200,n)).argsort(axis=1)]
        hits+=sum(h(samples)>=observed-1e-12)
    records=[dict(model='animal-label permutation of rank H',term='four lines',estimate=observed,p=(hits+1)/20001)]
    inv=pd.read_csv(out/'insertion_flow.csv')
    ds=pd.concat([pd.read_csv(root/g/'processing'/f'{g}_LFP_insertion_results.csv') for g in levels])
    ds=ds[ds.subregion.eq('MOs2/3')].drop(columns='genotype').merge(subjects[['subject','genotype','sex','birth_date']],on='subject')
    ds=ds.merge(inv[['pid','date']],on='pid',validate='many_to_one')
    ds['age_days']=(pd.to_datetime(ds.date,format='ISO8601').dt.normalize()-pd.to_datetime(ds.birth_date)).dt.days
    ds=ds.dropna(subset=['genotype','age_days','sex'])
    ds['log_power']=np.log(ds[col]);ds['age_c']=(ds.age_days-ds.age_days.mean())/30
    ds['genotype']=pd.Categorical(ds.genotype,levels)
    for name,frame in [('animal HC3',ds.groupby(['subject','genotype','sex'],observed=True,as_index=False).agg(log_power=('log_power','median'),age_c=('age_c','median'))),('insertion random subject intercept',ds)]:
        try:
            formula='log_power ~ C(genotype) + C(sex) + age_c'
            if name=='animal HC3': fit=ols(formula,frame).fit(cov_type='HC3')
            else:
                with warnings.catch_warnings(record=True) as ws:
                    fit=mixedlm(formula,frame,groups=frame.subject).fit(reml=True,method='powell',disp=False)
                    if not fit.converged:raise ValueError('nonconvergence')
                    records.append(dict(model=name,term='diagnostics',note=' | '.join(str(w.message) for w in ws)))
            for term in fit.params.index:
                records.append(dict(model=name,term=term,estimate=fit.params[term],p=fit.pvalues[term],lo=fit.conf_int().loc[term,0],hi=fit.conf_int().loc[term,1],n_mice=frame.subject.nunique(),n_rows=len(frame)))
        except Exception as exc: records.append(dict(model=name,term='unavailable',note=str(exc)))
    pd.DataFrame(records).to_csv(out/'focus_sensitivity.csv',index=False)
    ds[['pid','subject','genotype','sex','age_days',col]].to_csv(out/'focus_covariates.csv',index=False)
