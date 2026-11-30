"""Animal-level inference. Each endpoint has one observation per mouse."""
from functools import lru_cache
from itertools import combinations
import hashlib

import numpy as np
import pandas as pd
from scipy import optimize, stats

GROUPS = ['WT', 'Fmr1', 'Cntnap2', 'Shank3B']
KEY = ['domain', 'region', 'site', 'metric']


def seed(key):
    return int.from_bytes(hashlib.sha256(str(key).encode()).digest()[:8], 'little')


@lru_cache(None)
def mde(a, b):
    """Standardized difference at 80% power, two-sided alpha .05, equal variance t model."""
    df = a + b - 2
    crit = stats.t.ppf(.975, df)
    def loss(d):
        nc = d / np.sqrt(1/a + 1/b)
        return stats.nct.sf(crit, df, nc) + stats.nct.cdf(-crit, df, nc) - .8
    return optimize.brentq(loss, 0, 3)


def pair(a, b, rng):
    signs = np.sign(b[:, None] - a)
    n, m = len(a), len(b)
    wa = rng.multinomial(n, np.repeat(1/n, n), 2000)
    wb = rng.multinomial(m, np.repeat(1/m, m), 2000)
    boot = np.einsum('bi,ij,bj->b', wb, signs, wa, optimize=False)/(m*n)
    lo, hi = np.quantile(boot, [.025, .975])
    total = signs.sum()
    loo = np.r_[(total-signs.sum(0))/(m*(n-1)), (total-signs.sum(1))/((m-1)*n)]
    return dict(n_a=n, n_b=m, median_a=np.median(a), median_b=np.median(b),
                delta=signs.mean(), ci_low=lo, ci_high=hi, loo_min=loo.min(), loo_max=loo.max(),
                d_mde80=mde(n,m), p=stats.mannwhitneyu(b,a,method='auto').pvalue)


def correct(rows):
    out = pd.DataFrame(rows)
    if len(out):
        out['q'] = out.groupby('domain')['p'].transform(lambda p: stats.false_discovery_control(p))
        out['family_tests'] = out.groupby('domain').p.transform('size')
    return out


def analyze(data, out):
    data = data.loc[np.isfinite(data.value)].copy()
    if data.duplicated(KEY+['subject']).any() or (data.groupby('subject').genotype.nunique()>1).any():
        raise ValueError('Duplicate subject per endpoint or inconsistent genotype')
    omnibus, pairs, coverage = [], [], []
    for key, d in data.groupby(KEY, sort=True):
        descriptor = dict(zip(KEY,key))
        groups = {g: d.loc[d.genotype.eq(g),'value'].to_numpy() for g in GROUPS}
        coverage.append(dict(**descriptor, **{g:len(a) for g,a in groups.items()}))
        if min(map(len,groups.values())) >= 5:
            vals=list(groups.values())
            kw=stats.kruskal(*vals) if np.ptp(np.concatenate(vals)) else (0,1)
            row=dict(**descriptor, h=kw[0], p=kw[1], epsilon2=max(0,(kw[0]-3)/(len(d)-4)))
            if key[3].endswith('absolute_uv2') and (d.value>0).all():
                logs=[np.log(x) for x in vals]
                if all(np.var(x)>0 for x in logs):
                    row['p_welch_log_sensitivity']=stats.f_oneway(*logs,equal_var=False).pvalue
            omnibus.append(row)
        for a,b in combinations(GROUPS,2):
            if min(len(groups[a]),len(groups[b]))>=5:
                pairs.append(dict(**descriptor,a=a,b=b,**pair(groups[a],groups[b],np.random.default_rng(seed((key,a,b))))))
    for name, table in [('coverage',pd.DataFrame(coverage)),('omnibus',correct(omnibus)),('pairwise',correct(pairs))]:
        table.to_csv(out/f'{name}.csv',index=False)
    return correct(omnibus),correct(pairs)
