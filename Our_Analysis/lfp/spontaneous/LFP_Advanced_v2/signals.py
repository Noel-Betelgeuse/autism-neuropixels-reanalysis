"""Compute insertion-level spectra, oscillation dynamics, and within-probe connectivity."""
from itertools import combinations
import numpy as np
import pandas as pd
from scipy import signal, ndimage
from inference import seed

BANDS={'Delta':(1,4),'Theta':(4,8),'Alpha-like':(8,12),'Beta':(12,30),'Low gamma':(30,55),'High gamma':(65,100)}
integrate=np.trapezoid


def load(path):
    with np.load(path/'epochs.npz') as z:
        uv=z['uv']; fs=float(z['fs']); good=z['good']
    sites=pd.read_csv(path/'contacts.csv')
    return uv[:,:-1],uv[:,-1:],good,fs,sites


def groups(sites):
    for region,d in sites.groupby('region'):
        yield region,'ALL',d.index.to_numpy()
        for site,s in d.groupby('site'):
            if site!=region: yield region,site,s.index.to_numpy()


def mask(x,good,k=3):
    rms=x.std(-1)
    vals=np.where(good,rms,np.nan)
    def upper(v):
        q=np.nanquantile(v,[.25,.75],axis=0)
        return q[1]+k*(q[1]-q[0])
    med=np.nanmedian(vals,axis=1)
    keep=good&(med<=upper(med))[:,None]
    return keep&(rms<=upper(np.where(keep,rms,np.nan)))


def add(rows,domain,reg,site,metric,value):
    if np.isfinite(value):
        rows.append(dict(domain=domain,region=reg,site=site,metric=metric,value=float(value)))


def spectral(path,out):
    from fooof import FOOOF
    x,ref,good,fs,sites=load(path)
    rows=[]; peaks=[]; curves=[]; qc=[]
    for reg,site,idx in groups(sites):
        keep=mask(x[:,idx],good[:,idx])
        for reference,series in [('native',x[:,idx]),('median_ref',x[:,idx]-ref)]:
            f,p=signal.periodogram(series,fs,window='hann',detrend='linear',axis=-1)
            use=(f>=1)&(f<=110); f=f[use];p=p[:,:,use]
            for qc_mode,valid in [('tukey',keep),('hardware_only',good[:,idx])]:
                template=np.nanmedian(np.nanmean(np.where(valid[:,:,None],p,np.nan),axis=0),axis=0)
                if not np.isfinite(template).all() or np.min(template)<=0: continue
                dom='spectrum' if (reference,qc_mode)==('native','tukey') else 'sensitivity_'+reference+'_'+qc_mode
                def band(power,bounds):
                    ix=(f>=bounds[0])&(f<=bounds[1]);return integrate(power[ix],f[ix])
                total=band(template,(1,55))+band(template,(65,100))
                for name,bounds in BANDS.items():
                    power=band(template,bounds)
                    add(rows,dom,reg,site,name+'_absolute_uv2',power)
                    add(rows,dom,reg,site,name+'_relative_pct',100*power/total)
                if qc_mode!='tukey' or reference!='native': continue
                qc.append(dict(region=reg,site=site,contacts=len(idx),windows=len(x),
                               hardware_valid=int(good[:,idx].sum()),tukey_valid=int(valid.sum())))
                prob=template/template.sum()
                add(rows,dom,reg,site,'entropy_1_110',-(prob*np.log(prob)).sum()/np.log(len(prob)))
                curves.append(pd.DataFrame(dict(region=reg,site=site,hz=f,psd_uv2_hz=template)))
                for n in (5,10,20):
                    if len(x)>=n:
                        ii=np.linspace(0,len(x)-1,n,dtype=int)
                        h=np.nanmedian(np.nanmean(np.where(valid[ii,:,None],p[ii],np.nan),axis=0),axis=0)
                        add(rows,'window_count',reg,site,f'high_gamma_{n}_windows',band(h,(65,100)))
                model=FOOOF(peak_width_limits=(2,16),max_n_peaks=6,min_peak_height=.1,peak_threshold=2,verbose=False)
                line=(f>=55)&(f<=65)
                fitted=template.copy()
                fitted[line]=10**np.interp(f[line],f[~line],np.log10(template[~line]))
                model.fit(f,fitted,[3,100])
                if model.has_model:
                    offset,exponent=model.aperiodic_params_
                    background=10**offset/f**exponent
                    curves[-1]['aperiodic_uv2_hz']=background
                    curves[-1]['fit_log10']=np.interp(f,model.freqs,model.fooofed_spectrum_,left=np.nan,right=np.nan)
                    add(rows,dom,reg,site,'fit_r2',model.r_squared_)
                    add(rows,dom,reg,site,'fit_mae_log10',model.error_)
                    if model.r_squared_>=.8:
                        add(rows,dom,reg,site,'aperiodic_exponent',exponent)
                        add(rows,dom,reg,site,'aperiodic_offset',offset)
                        for name,(lo,hi) in BANDS.items():
                            if lo>=3: add(rows,dom,reg,site,name+'_excess_uv2',band(template-background,(lo,hi)))
                        valid_peaks=[(cf,amp,bw) for cf,amp,bw in model.peak_params_ if cf+bw/2<55 or cf-bw/2>65]
                        for band_name,(low,high) in BANDS.items():
                            if low<3:continue
                            candidates=[v for v in valid_peaks if low<=v[0]<high]
                            add(rows,'peak_presence',reg,site,band_name+'_detected',float(bool(candidates)))
                            if candidates:
                                peak=max(candidates,key=lambda v:v[1])
                                for attr,value in zip(('hz','height_log10','bandwidth_hz'),peak):
                                    add(rows,'detected_peaks',reg,site,band_name+'_'+attr,value)
                        for cf,amp,bw in model.peak_params_:
                            if cf-bw/2<=65 and cf+bw/2>=55: continue
                            peaks.append(dict(region=reg,site=site,hz=cf,height_log10=amp,bandwidth_hz=bw))
    pd.DataFrame(peaks,columns=['region','site','hz','height_log10','bandwidth_hz']).to_csv(out/'peaks.csv',index=False)
    pd.concat(curves).to_csv(out/'curves.csv',index=False)
    pd.DataFrame(qc).to_csv(out/'qc.csv',index=False)
    return rows


def analytic(x,fs,bounds):
    sos=signal.butter(3,bounds,fs=fs,btype='bandpass',output='sos')
    return signal.hilbert(signal.sosfiltfilt(sos,x,axis=-1),axis=-1)


def representative(x,ref,good,sites,idx):
    # Choose the central contact among those with the largest number of hardware-valid windows.
    n=good[:,idx].sum(0); candidates=idx[n==max(n)]
    center=sites.loc[idx,'y'].median()
    ch=min(candidates,key=lambda j:(abs(sites.y[j]-center),j))
    return (x[:,ch]-ref[:,0]),good[:,ch],ch


def dynamics(path,out):
    import pywt
    rows=[]; events=[]; maps={}
    x,ref,good,fs,sites=load(path)
    for reg,site,idx in groups(sites):
        v,valid,ch=representative(x,ref,good,sites,idx)
        v=v[valid]
        if not len(v): continue
        seconds=v.shape[-1]/fs
        freqs=np.geomspace(max(4,8/seconds),95,28)
        coef,_=pywt.cwt(v,pywt.central_frequency('cmor1.5-1.0')*fs/freqs,'cmor1.5-1.0',sampling_period=1/fs,method='fft')
        power=(np.abs(coef)**2).mean(1)
        for j,freq in enumerate(freqs):
            edge=int(np.ceil(2*fs/freq))
            power[j,:edge]=np.nan; power[j,-edge:]=np.nan
        maps[f'{reg}_{site}'.replace('/','-')]=power[:,::5].astype('f')
        maps['hz']=freqs;maps['t']=np.arange(0,v.shape[-1],5)/fs
        for name,(lo,hi) in BANDS.items():
            if seconds*lo<8: continue
            edge=int(np.ceil(fs/lo)); amp=np.abs(analytic(v,fs,(lo,hi)))[:,edge:-edge]
            threshold=np.quantile(amp,.75)
            duration=[]; amplitude=[]; gaps=[]; rates=[]
            for win,a in enumerate(amp):
                change=np.diff(np.r_[False,a>threshold,False].astype(int))
                starts=np.where(change==1)[0];ends=np.where(change==-1)[0]
                keep=(ends-starts)>=np.ceil(3*fs/np.mean([lo,hi]))
                # Exclude boundary-truncated events.
                keep &= (starts>0)&(ends<len(a))
                starts,ends=starts[keep],ends[keep]
                rates.append(len(starts)*fs/len(a))
                gaps.extend((starts[1:]-ends[:-1])/fs)
                for s,e in zip(starts,ends):
                    duration.append((e-s)/fs);amplitude.append(a[s:e].max())
                    events.append((reg,site,name,int(np.flatnonzero(valid)[win]),(edge+s)/fs,(e-s)/fs,a[s:e].max()))
            for metric,val in [('rate_hz',np.mean(rates)),('occupancy',sum(duration)/(amp.size/fs)),('window_rate_sd',np.std(rates))]:
                add(rows,'bursts',reg,site,name+'_'+metric,val)
            for metric,vals in [('duration_s',duration),('peak_uv',amplitude),('interburst_s',gaps)]:
                if vals: add(rows,'bursts',reg,site,name+'_'+metric,np.median(vals))
        # Keep separate uninterrupted epochs. Require >=10 cycles at 4 Hz after edge trimming.
        if seconds>=3.5 and len(v)>=10:
            phase=np.angle(analytic(v,fs,(4,8)))[:,int(.5*fs):-int(.5*fs)]
            amp=np.abs(analytic(v,fs,(65,100)))[:,int(.5*fs):-int(.5*fs)]
            def coupling(a):return abs(np.mean((a-a.mean(axis=1,keepdims=True))*np.exp(1j*phase)))/np.mean(a)
            obs=coupling(amp);rng=np.random.default_rng(seed((reg,site)))
            null=[coupling(np.stack([np.roll(a,rng.integers(len(a)//4,3*len(a)//4)) for a in amp])) for _ in range(199)]
            add(rows,'pac',reg,site,'theta_highgamma_coupling',obs)
            add(rows,'pac_diagnostics',reg,site,'surrogate_p',(1+np.sum(np.asarray(null)>=obs))/200)
    np.savez_compressed(out/'wavelet.npz',**maps)
    pd.DataFrame(events,columns=['region','site','band','window','onset_s','duration_s','peak_uv']).to_csv(out/'bursts.csv',index=False)
    return rows


def connectivity(path,out):
    x,ref,good,fs,sites=load(path)
    rows=[]
    # Disjoint anatomical parcels on a single probe. Form a local depth bipolar signal in each.
    parcels={}
    for site,d in sites.groupby('site'):
        idx=d.index.to_numpy()
        mid=np.median(d.y)
        options=[(abs((sites.y[i]+sites.y[j])/2-mid),i,j) for i,j in combinations(idx,2)
                 if sites.x[i]==sites.x[j] and 20<=abs(sites.y[i]-sites.y[j])<=100]
        if not options: continue
        _,i,j=min(options)
        if sites.y[i]>sites.y[j]:i,j=j,i
        parcels[site]=((x[:,j]-x[:,i]),good[:,i]&good[:,j])
    for a,b in combinations(sorted(parcels),2):
        u,gu=parcels[a];v,gv=parcels[b];valid=gu&gv
        if valid.sum()<5:continue
        taper=signal.windows.hann(x.shape[-1],sym=False)
        U=np.fft.rfft(signal.detrend(u[valid])*taper); V=np.fft.rfft(signal.detrend(v[valid])*taper)
        cs=U*V.conj(); im=cs.imag
        coh=cs.mean(0)/np.sqrt(np.mean(abs(U)**2,0)*np.mean(abs(V)**2,0))
        with np.errstate(divide='ignore',invalid='ignore'):
            wpli=abs(im.sum(0))/abs(im).sum(0)
        f=np.fft.rfftfreq(x.shape[-1],1/fs)
        for name,(l,h) in BANDS.items():
            if l*x.shape[-1]/fs<4:continue
            ix=(f>=l)&(f<=h)
            for metric,arr in [('msc',abs(coh)**2),('imag_coh',coh.imag),('wpli',wpli),('pli',abs(np.sign(im).mean(0)))]:
                add(rows,'connectivity',a,b,name+'_'+metric,np.nanmean(arr[ix]))
    return rows
