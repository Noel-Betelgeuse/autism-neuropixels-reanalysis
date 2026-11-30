"""Balanced, one-insertion-per-mouse raw sensitivity analysis of MOs2/3."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import tempfile
import numpy as np
import pandas as pd
from scipy import signal
import acquire
from signals import load,mask
from inference import GROUPS,analyze
from source import Source


def run(args,root,inv,parent,log,stage):
    candidates=pd.concat([pd.read_csv(root/g/'processing'/f'{g}_LFP_insertion_results.csv') for g in GROUPS])
    ids=candidates[candidates.subregion.eq('MOs2/3')].sort_values('pid').drop_duplicates('subject').pid
    planned=inv[inv.pid.isin(ids)].sort_values('pid')
    planned.to_csv(parent/'planned.csv',index=False)
    if len(args.lengths)!=1 or args.lengths[0]!=2:raise ValueError('Motor sensitivity uses 2-s windows')
    def analyze_one(row):
        base=parent/'insertions'/row.pid
        def extract(o):
            with tempfile.TemporaryDirectory(dir=args.cache) as tmp:
                acquire.acquire(Source(tmp),row,o,args.windows,2)
        path=stage(base,'acquisition',extract,log,row.pid)
        if path is None:return None
        def compute(o):
            x,ref,good,fs,sites=load(path)
            idx=sites.index[sites.site=='MOs2/3'].to_numpy()
            if not len(idx):raise ValueError('No verified MOs2/3 contacts')
            x=x[:,idx];valid=mask(x,good[:,idx]);rows=[]
            for name,v in [('native',x),('median_ref',x-ref)]:
                f,p=signal.periodogram(v,fs,window='hann',detrend='linear',axis=-1)
                high=(f>=65)&(f<=100)
                power=np.trapezoid(p[:,:,high],f[high],axis=-1)
                for rule,keep in [('tukey',valid),('hardware_only',good[:,idx])]:
                    avg=np.nanmean(np.where(keep,power,np.nan),axis=0)
                    value=np.nanmedian(avg)
                    if not np.isfinite(value):continue
                    rows.append(dict(pid=row.pid,subject=row.subject,genotype=row.genotype,region='MOs',site='MOs2/3',
                                metric='High gamma_absolute_uv2',domain=f'motor_{name}_{rule}',value=value,
                                valid_channel_windows=int(keep.sum()),channels=len(idx),windows=len(x)))
            pd.DataFrame(rows).to_csv(o/'metrics.csv',index=False)
        dest=stage(base,'power',compute,log,row.pid)
        if dest and (dest/'metrics.csv').stat().st_size>3:return pd.read_csv(dest/'metrics.csv')
        return None
    args.cache.mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool: results=list(pool.map(analyze_one,planned.itertuples()))
    tables=[r for r in results if r is not None]
    summary=Path(tempfile.mkdtemp(prefix='summary_',dir=parent))
    if tables:
        data=pd.concat(tables,ignore_index=True)
        data.to_csv(summary/'mouse_power.csv',index=False);analyze(data[data.genotype.isin(GROUPS)],summary)
    (parent/'latest_summary.txt').write_text(summary.name)
    import qc_summary
    stage(summary,'behavior_reference_qc',lambda o:qc_summary.summarize(parent,o),log,'motor cohort')
    from cohort import summarize
    summarize(parent,root,args.cache,min(args.jobs,3))
    return parent
