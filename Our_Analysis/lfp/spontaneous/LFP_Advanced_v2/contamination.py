"""MOs2/3 high-frequency sensitivity to local sorted spike times and reference choice."""
import numpy as np
import pandas as pd
from scipy import signal
from source import pick
from signals import load,add
from inference import seed


def test(src,row,path,out):
    x,ref,good,fs,sites=load(path)
    target=sites.index[sites.site.eq('MOs2/3')].to_numpy()
    if not len(target): return []
    cat=src.catalogue(row.eid)
    anchors=[r for r in cat if r['collection'].split('/')[:2]==['alf',row.probe] and r['name']=='clusters.channels.npy']
    if len(anchors)>1: anchors=[r for r in anchors if r['default_dataset']]
    if len(anchors)!=1:raise ValueError('Ambiguous sorting anchor')
    anchor=anchors[0]
    def attr(k):
        return np.load(src.file(pick(cat,anchor['collection'],k,anchor['revision']))).ravel()
    raw=attr('channels.rawInd.npy').astype(int)
    col,rev=anchor['collection'],anchor['revision']
    xy=np.load(src.file(pick(cat,col,'channels.localCoordinates.npy',rev)))
    if len(raw)!=len(xy) or len(np.unique(raw))!=len(raw): raise ValueError('Sorting geometry mismatch')
    shared=sites.set_index('raw').reindex(raw)
    valid_xy=shared.x.notna().to_numpy()
    if not np.any(valid_xy) or not np.allclose(xy[valid_xy],shared.loc[valid_xy,['x','y']]):
        raise ValueError('Sorting coordinates disagree with LF mapping')
    peak=raw[attr('clusters.channels.npy').astype(int)]
    times=attr('spikes.times.npy');labels=attr('spikes.clusters.npy')
    w=pd.read_csv(path/'windows.csv')
    ix=target[np.argmin(np.abs(sites.loc[target,'y'].to_numpy()-sites.loc[target,'y'].median()))]
    pos=sites.loc[ix,['x','y']].to_numpy(dtype=float)
    near=sites.raw[np.hypot(sites.x-pos[0],sites.y-pos[1])<=50]
    ids=np.where(np.isin(peak,near))[0]
    if not len(ids):raise ValueError('No local sorted clusters')
    rows=[]; log=[];rng=np.random.default_rng(seed(row.pid))
    for i,win in enumerate(w.itertuples()):
        if not good[i,ix]:continue
        a,b=np.searchsorted(times,[win.lf_start_session,win.lf_end_session])
        local=times[a:b][np.isin(labels[a:b],ids)]
        n=x.shape[-1];t=np.arange(n)
        indices=np.floor((local-win.lf_start_session)*n/(win.lf_end_session-win.lf_start_session)).astype(int)
        remove=np.zeros(n,bool)
        for j in range(-1,2):remove[np.clip(indices+j,0,n-1)]=True
        if remove.mean()>.25:continue
        v=x[i,ix]; sham=np.roll(remove,rng.integers(n//4,3*n//4))
        signals={'native':v,'common_median':v-ref[i,0],
                 'local_spike_interpolation':np.interp(t,t[~remove],v[~remove]),
                 'shifted_mask_control':np.interp(t,t[~sham],v[~sham])}
        record=dict(window=i,masked_fraction=remove.mean(),local_spikes=len(indices),raw_channel=int(sites.raw[ix]))
        for name,data in signals.items():
            f,p=signal.periodogram(data,fs,window='hann',detrend='linear')
            select=(f>=65)&(f<=100)
            record[name]=np.trapezoid(p[select],f[select])
        log.append(record)
    df=pd.DataFrame(log)
    df.to_csv(out/'interpolation.csv',index=False)
    if len(df):
        for name in ['native','common_median','local_spike_interpolation','shifted_mask_control']:
            add(rows,'contamination','MOs','MOs2/3',name+'_absolute_uv2',df[name].median())
    return rows
