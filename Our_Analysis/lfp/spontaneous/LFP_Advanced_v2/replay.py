"""Recover v1 native power in the archived windows without executing Colab notebooks."""
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from scipy import signal
from source import Raw,map_channels
from signals import BANDS


def replay(src,row,root,out):
    base=root/row.old_group/'processing'
    w=pd.read_csv(base/'per_insertion'/(row.pid+'_windows.csv'))
    old=pd.read_csv(base/'per_insertion'/(row.pid+'.csv'))
    cat=src.catalogue(row.eid)
    raw=Raw(src,cat,row.probe)
    sites,audit=map_channels(src,cat,row.probe,raw.reader)
    idx=sites.loc[sites.site=='MOs2/3','raw'].to_numpy()
    if not len(idx):raise ValueError('No verified MOs2/3')
    def one(r):
        v,_=raw.samples(r.start_s,r.end_s)
        v=v[:,idx].astype('d')
        f,p=signal.periodogram(v,raw.fs,axis=0,window='hann',detrend='linear')
        def band(l,h):
            take=(f>=l)&(f<=h)
            return np.trapezoid(p[take].astype('f'),f[take],axis=0)
        pw=np.stack([band(*bounds) for bounds in BANDS.values()])
        return np.std(v,axis=0),pw,100*pw/(band(1,55)+band(65,100))
    with ThreadPoolExecutor(max_workers=3) as pool: results=list(pool.map(one,w.itertuples()))
    rms,pabs,prel=map(np.stack,zip(*results))
    def tukey(vals):
        q=np.quantile(vals,[.25,.75],axis=0);return vals<=q[1]+3*(q[1]-q[0])
    win=tukey(np.median(rms,axis=1))
    keep=np.broadcast_to(win[:,None],rms.shape).copy()
    if win.sum()>=4:keep[win]=tukey(rms[win])
    saved=old[old.subregion=='MOs2/3'].iloc[0]
    rows=[]
    for label,p in [('absolute_uv2',pabs),('relative_pct',prel)]:
        for j,band in enumerate(BANDS):
            metric=band+'_'+label
            obs=np.nanmedian(np.nanmean(np.where(keep,p[:,j],np.nan),axis=0))
            rows.append(dict(pid=row.pid,subject=row.subject,group=row.old_group,metric=metric,archived=saved[metric],replayed=obs,
                             difference_pct=100*(obs/saved[metric]-1),windows=len(w),contacts=len(idx),archived_contacts=saved.n_channels))
    pd.DataFrame(rows).to_csv(out/'replay.csv',index=False)
