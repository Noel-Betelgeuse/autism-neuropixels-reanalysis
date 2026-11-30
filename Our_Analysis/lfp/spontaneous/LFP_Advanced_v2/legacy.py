"""Reproduce published tables and audit inputs before raw-signal inference."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy import stats
from inference import GROUPS, analyze


def run(root,out,subjects):
    frames, insertions, logs, inventories, checks = [], [], [], [], []
    for g in GROUPS:
        base=root/g/'processing'
        def read(kind): return pd.read_csv(base/f'{g}_LFP_{kind}.csv')
        a,i,l,inv = map(read,['all_animal_results','insertion_results','processing_log','inventory'])
        metrics=[c for c in a if c.endswith(('absolute_uv2','relative_pct'))]
        ix=['subject','genotype','region','subregion']
        expected=i.groupby(ix)[metrics].median().sort_index()
        seen=a.set_index(ix)[metrics].sort_index()
        checks.append(dict(group=g, same_index=expected.index.equals(seen.index),
                           max_abs_error=np.max(np.abs(expected-seen).to_numpy())))
        frames.append(a); insertions.append(i); logs.append(l.assign(genotype=g)); inventories.append(inv)
    a,i,l,inv=map(pd.concat,(frames,insertions,logs,inventories))
    pd.DataFrame(checks).to_csv(out/'aggregation_audit.csv',index=False)
    inv.merge(l,on=['genotype','subject','pid'],how='left').to_csv(out/'insertion_flow.csv',index=False)
    historical=[]
    for g in GROUPS[1:]:
        path=root/'genotype_comparison'/f'WT_vs_{g}'/f'WT_vs_{g}_LFP_statistics.csv'
        d=pd.read_csv(path)
        d['q_recomputed']=d.groupby(['analysis_level','metric']).p_raw.transform(stats.false_discovery_control)
        def repeat(row):
            s=a[(a.region==row.region)&(a.subregion==row.subregion)]
            col=row.band+'_'+row.metric
            return stats.mannwhitneyu(s.loc[s.genotype=='WT', col],s.loc[s.genotype==g,col]).pvalue
        d['p_recomputed']=d.apply(repeat,axis=1)
        historical.append(d.assign(comparison=g))
    pd.concat(historical).to_csv(out/'historical_fdr.csv',index=False)
    drops=[]
    for reg, sub in i.groupby('region'):
        base=sub[sub.subregion=='ALL'].set_index('pid').sort_index()
        # The v1 grouping definition assigns the same contacts if only the parent acronym occurs.
        if set(sub.subregion)=={'ALL',reg}:
            other=sub[sub.subregion==reg].set_index('pid').sort_index()
            if base[metrics+['n_channels']].equals(other[metrics+['n_channels']]):
                drops.append(reg)
    (out/'duplicates.json').write_text(json.dumps(drops))
    a=a[~((a.region==a.subregion)&a.region.isin(drops))]
    subjects=subjects.rename(columns={'genotype':'metadata_genotype'})
    a=a.merge(subjects[['subject','metadata_genotype']],on='subject',how='left',validate='many_to_one')
    a['historical_group']=a.genotype
    a['genotype']=a.metadata_genotype
    a.to_csv(out/'animals_with_provenance.csv',index=False)
    data=a[a.genotype.isin(GROUPS)].melt(id_vars=['subject','genotype','region','subregion'],
                                        value_vars=metrics,var_name='metric',value_name='value')
    data=data.rename(columns={'subregion':'site'}).assign(domain='legacy_power')
    return data,analyze(data,out)
