"""Build one validated, synchronized insertion checkpoint."""
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import numpy as np
import pandas as pd
from scipy.signal import resample_poly
from fractions import Fraction
from source import pick, Raw, map_channels, windows


def acquire(src,row,out,limit=30,length=2):
    cat=src.catalogue(row.eid)
    (out/'datasets.json').write_text(json.dumps([{k:r[k] for k in ('name','collection','revision','url','hash','default_dataset')} for r in cat],indent=1))
    raw=Raw(src,cat,row.probe)
    sites,audit=map_channels(src,cat,row.probe,raw.reader)
    (out/'anatomy.json').write_text(json.dumps(audit))
    if sites.empty: raise ValueError('No target regions in verified anatomy')
    trials=pd.read_parquet(src.file(pick(cat,'alf','_ibl_trials.table.pqt')))
    moves=np.load(src.file(pick(cat,'alf','_ibl_wheelMoves.intervals.npy')))
    w=windows(trials,moves,row.eid,length,limit)
    if w.empty: raise ValueError('Insufficient uninterrupted intertrial wheel-still time')
    # Fixed 500 Hz analysis rate, anti-aliased before decimation.
    ratio=Fraction(500/raw.fs).limit_denominator(1000)
    fs=raw.fs*ratio.numerator/ratio.denominator
    ids=sites.raw.to_numpy()
    if len(ids)!=len(set(ids)) or not np.isfinite(raw.scale).all() or np.min(raw.scale)<=0: raise ValueError('Invalid scale or channel ids')
    def read(r):
        v,s=raw.samples(r.start,r.end)
        rms=np.std(v,axis=0)
        usable=np.isfinite(rms)&(rms>0)
        # Exclude dead and extreme-noise contacts from the common median.
        med=np.median(rms[usable])
        usable &= (rms>=med/10)&(rms<=10*med)
        if usable.sum()<4: raise ValueError('Too few reference contacts')
        ref=np.median(v[:,usable],axis=1)
        matrix=np.column_stack([v[:,ids],ref])
        return resample_poly(matrix,ratio.numerator,ratio.denominator,axis=0,padtype='line').T.astype('f'),s,usable[ids]
    values={}; failures=[]
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs={pool.submit(read,r):i for i,r in w.iterrows()}
        for fut in as_completed(jobs):
            idx=jobs[fut]
            try: values[idx]=fut.result()
            except Exception as e: failures.append({'index':idx,'reason':str(e)})
    (out/'window_errors.json').write_text(json.dumps(failures))
    if not values: raise ValueError('No acquired windows: '+str(failures[:1]))
    idx=sorted(values); w=w.loc[idx].copy()
    w['lf_sample']=[values[i][1] for i in idx]
    # Save exact session-clock start/end of the sampled LF block.
    w['lf_start_session']=np.interp(w.lf_sample*raw.apfs/raw.fs,raw.sync[:,0],raw.sync[:,1])
    w['lf_end_session']=np.interp((w.lf_sample+round(length*raw.fs))*raw.apfs/raw.fs,raw.sync[:,0],raw.sync[:,1])
    w.to_csv(out/'windows.csv',index=False)
    sites.to_csv(out/'contacts.csv',index=False)
    (out/'calibration.json').write_text(json.dumps(dict(lf_hz=raw.fs,ap_hz=raw.apfs,uv_per_count=raw.scale.tolist(),
        hardware_reference=raw.reader.meta.get('imroTbl'),n_sync=int(raw.reader.nsync),requested_windows=len(jobs),
        sync_range_session=raw.sync[[0,-1],1].tolist(),source_cbin=raw.bin['url'])))
    np.savez_compressed(out/'epochs.npz',uv=np.stack([values[i][0] for i in idx]),good=np.stack([values[i][2] for i in idx]),fs=fs)
