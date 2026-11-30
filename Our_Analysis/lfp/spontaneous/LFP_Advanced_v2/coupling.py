"""Single-unit phase estimates and point-process coherency on disjoint epochs."""
import numpy as np
import pandas as pd
from scipy import signal
from inference import seed
from signals import analytic,BANDS,load,add
from source import pick


def ppc(phases):
    n=len(phases)
    return (abs(np.exp(1j*phases).sum())**2-n)/(n*(n-1))


def coupling(src,row,path,out,legacy):
    x,ref,good,fs,sites=load(path)
    w=pd.read_csv(path/'windows.csv')
    cat=src.catalogue(row.eid)
    cols=sorted({r['collection'] for r in cat if r['collection'].split('/')[:2]==['alf',row.probe] and r['name']=='clusters.channels.npy'})
    if len(cols)!=1: raise ValueError('No unique sorting collection')
    col=cols[0]
    anchor=pick(cat,col,'clusters.channels.npy');rev=anchor['revision']
    def attr(name):
        p=src.file(pick(cat,col,name,rev))
        return pd.read_parquet(p) if p.suffix=='.pqt' else np.load(p).ravel()
    times=attr('spikes.times.npy'); labels=attr('spikes.clusters.npy')
    channels=attr('clusters.channels.npy').astype(int); raw=attr('channels.rawInd.npy').astype(int)
    metrics=attr('clusters.metrics.pqt')
    if 'label' not in metrics or 'cluster_id' not in metrics:raise ValueError('Missing unit QC or IDs')
    xy=np.load(src.file(pick(cat,col,'channels.localCoordinates.npy',rev)))
    if len(raw)!=len(xy) or len(np.unique(raw))!=len(raw): raise ValueError('Sorting geometry mismatch')
    shared=sites.set_index('raw').reindex(raw)
    valid_xy=shared.x.notna().to_numpy()
    if not np.any(valid_xy) or not np.allclose(xy[valid_xy],shared.loc[valid_xy,['x','y']]):
        raise ValueError('Sorting coordinates disagree with LF mapping')
    if len(times)!=len(labels) or np.any(np.diff(times)<0):raise ValueError('Invalid spike times')
    cuts=[]
    for r in w.itertuples():
        lo,hi=np.searchsorted(times,[r.lf_start_session,r.lf_end_session])
        s=np.floor((times[lo:hi]-r.lf_start_session)/(r.lf_end_session-r.lf_start_session)*x.shape[-1]).astype(int)
        cuts.append((s,labels[lo:hi]))
    rows=[]; unitrows=[]; hist=[]; status=[]
    depth=sites.y.to_numpy(); lut=dict(zip(sites.raw,sites.index))
    for uid in metrics.loc[metrics.label.eq(1),'cluster_id'].astype(int):
        if uid<0 or uid>=len(channels):continue
        j=lut.get(raw[channels[uid]])
        if j is None:continue
        reg,site=sites.loc[j,['region','site']]
        dist=np.hypot(depth-depth[j],sites.x.to_numpy()-sites.x[j])
        far=np.flatnonzero((sites.site==site)&(dist>=100)&(dist<=400))
        if not len(far):
            status.append((uid,'no same-parcel field contact 100–400 um away'));continue
        k=far[np.argmin(dist[far])]
        valid=good[:,j]&good[:,k]
        if valid.sum()<5:continue
        spikes=[s[l==uid] for (s,l),ok in zip(cuts,valid) if ok]
        v=x[valid,k]-ref[valid,0]
        counts=np.zeros_like(v)
        for e,s in enumerate(spikes):np.add.at(counts[e],s,1)
        taper=signal.windows.hann(v.shape[-1],sym=False)
        U=np.fft.rfft(signal.detrend(v)*taper); V=np.fft.rfft((counts-counts.mean(1,keepdims=True))*taper)
        with np.errstate(divide='ignore',invalid='ignore'):
            sfc=abs(np.mean(U*V.conj(),0))**2/(np.mean(abs(U)**2,0)*np.mean(abs(V)**2,0))
        freq=np.fft.rfftfreq(v.shape[-1],1/fs)
        for name,(lo,hi) in BANDS.items():
            if v.shape[-1]/fs*lo<8:continue
            edge=int(np.ceil(fs/lo))
            osc=np.angle(analytic(v,fs,(lo,hi)))
            s=[i[(i>=edge)&(i<v.shape[-1]-edge)] for i in spikes]
            phases=[a[t] for a,t in zip(osc,s)]
            p=np.concatenate(phases)
            if len(p)<30 or sum(bool(len(a)) for a in phases)<3:continue
            z=np.exp(1j*p).mean()
            rng=np.random.default_rng(seed((row.pid,uid,name)))
            matched=np.mean([abs(np.exp(1j*rng.choice(p,30,replace=False)).mean()) for _ in range(50)])
            vec=np.array([np.exp(1j*a).sum() for a in phases])
            sizes=np.array(list(map(len,phases)))
            across=(abs(vec.sum())**2-(abs(vec)**2).sum())/(sizes.sum()**2-(sizes**2).sum())
            near=np.angle(analytic(x[valid,j]-ref[valid,0],fs,(lo,hi)))
            same=np.concatenate([a[t] for a,t in zip(near,s)])
            unitrows.append(dict(cluster_id=uid,region=reg,site=site,band=name,n_spikes=len(p),n_windows=len(v),
                distance_um=dist[k],plv=abs(z),preferred_rad=np.angle(z),ppc=ppc(p),ppc_between_windows=across,
                plv_matched30=matched,same_contact_ppc=ppc(same),sfc=np.nanmean(sfc[(freq>=lo)&(freq<=hi)])))
            hist.extend((uid,reg,site,name,i,int(c)) for i,c in enumerate(np.histogram(p,bins=np.linspace(-np.pi,np.pi,19))[0]))
    units=pd.DataFrame(unitrows)
    if len(units):
        # Historical files are organized by the archived label, including unresolved lines.
        historical_group=getattr(row,'old_group',row.genotype)
        f=legacy.parents[1]/'Spontaneous'/'03_processed_data'/historical_group/(row.pid+'.csv')
        if f.exists():
            old=pd.read_csv(f)
            if set(old.pid)=={row.pid} and not old.cluster_id.duplicated().any():
                units=units.merge(old[['cluster_id','fr_hz','cv2','burst_fraction_pct','original_region']],on='cluster_id',how='left',validate='many_to_one')
                units['sua_region_same']=units.original_region==units.site
        for (reg,site,band),d in units.groupby(['region','site','band']):
            for m in ['ppc','ppc_between_windows','plv','plv_matched30','sfc','same_contact_ppc']:
                add(rows,'spike_field',reg,site,band+'_'+m,d[m].median())
    units.to_csv(out/'units.csv',index=False)
    pd.DataFrame(status,columns=['unit','reason']).to_csv(out/'unit_exclusions.csv',index=False)
    pd.DataFrame(hist,columns=['unit','region','site','band','bin','count']).to_csv(out/'phase_hist.csv',index=False)
    return rows
