"""Render only figures supported by usable observations."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from inference import GROUPS

COLORS=['#3f5264','#337d9c','#a7502b','#766093']


def save(fig,path):
    fig.tight_layout();fig.savefig(path,dpi=150,bbox_inches='tight');plt.close(fig)


def legacy_figures(path):
    animals=pd.read_csv(path/'animals_with_provenance.csv')
    d=animals[animals.subregion.eq('MOs2/3')]
    col='High gamma_absolute_uv2'
    fig,ax=plt.subplots(figsize=(6,3.8))
    for j,g in enumerate(GROUPS):
        y=d.loc[d.genotype==g,col].sort_values()
        ax.scatter(j+np.random.default_rng(j).uniform(-.12,.12,len(y)),y,color=COLORS[j],alpha=.85)
        ax.plot([j-.2,j+.2],[np.median(y)]*2,color='black')
    ax.set(xticks=range(4),xticklabels=GROUPS,yscale='log',ylabel='65–100 Hz power (µV², log scale)',title='MOs2/3 · one point per mouse')
    save(fig,path/'individual.png')
    table=pd.read_csv(path/'pairwise.csv')
    d=table[(table.site=='MOs2/3')&(table.metric==col)].reset_index()
    fig,ax=plt.subplots(figsize=(6,3.5))
    ax.hlines(d.index,d.ci_low,d.ci_high);ax.scatter(d.delta,d.index,color='#a7502b')
    ax.axvline(0,lw=.8,color='grey');ax.set(yticks=d.index,yticklabels=d.b+' vs '+d.a,xlim=(-1.04,1.04),xlabel="Cliff's δ (pointwise bootstrap 95% CI)")
    save(fig,path/'effects.png')
    for label,sel in [('regional',table.site=='ALL'),('subregional',table.site!='ALL')]:
        ss=table[sel&(table.a=='WT')&(table.b=='Cntnap2')&table.metric.str.endswith('absolute_uv2')].copy()
        ss['parcel']=np.where(ss.site=='ALL',ss.region,ss.site)
        piv=ss.pivot(index='parcel',columns='metric',values='delta')
        fig,ax=plt.subplots(figsize=(7,4.5));im=ax.imshow(piv,vmin=-1,vmax=1,cmap='RdBu_r',aspect='auto')
        ax.set(yticks=range(len(piv)),yticklabels=piv.index,xticks=range(len(piv.columns)),xticklabels=[s.split('_')[0] for s in piv.columns],title="Cntnap2 vs WT · absolute power · Cliff's δ")
        ax.tick_params(axis='x',labelrotation=35);fig.colorbar(im,ax=ax);save(fig,path/(label+'.png'))


def raw_figures(acq,modules,out):
    spec=modules.get('spectral')
    if spec and (spec/'curves.csv').exists():
        d=pd.read_csv(spec/'curves.csv')
        site='MOs2/3' if 'MOs2/3' in set(d.site) else d.site.iloc[0]
        reg=d[d.site==site].region.iloc[0]
        d=d[(d.site==site)&(d.region==reg)]
        fig,ax=plt.subplots(figsize=(6,3.5));ax.loglog(d.hz,d.psd_uv2_hz,label='Observed')
        if 'aperiodic_uv2_hz' in d:ax.loglog(d.hz,d.aperiodic_uv2_hz,'--',label='Aperiodic')
        if 'fit_log10' in d:ax.loglog(d.hz,10**d.fit_log10,alpha=.7,label='Full fit')
        ax.axvspan(55,65,color='grey',alpha=.15);ax.legend();ax.set(xlabel='Frequency (Hz)',ylabel='PSD (µV²/Hz)',title=f'{reg} / {site}')
        save(fig,out/'spectrum.png')
    dyn=modules.get('dynamics')
    if dyn and (dyn/'wavelet.npz').exists():
        with np.load(dyn/'wavelet.npz') as z:
            keys=[k for k in z.files if k not in ('hz','t')]
            if keys:
                k='MOs_MOs2-3' if 'MOs_MOs2-3' in keys else keys[0]
                fig,ax=plt.subplots();im=ax.pcolormesh(z['t'],z['hz'],10*np.log10(np.maximum(z[k],1e-20)),shading='auto')
                ax.set(xlabel='Time from quiet-window start (s)',ylabel='Wavelet frequency (Hz)',title=k)
                fig.colorbar(im,ax=ax,label='Mean wavelet power (dB re 1 µV²)');save(fig,out/'wavelet.png')
        d=pd.read_csv(dyn/'bursts.csv')
        if len(d):
            d=d[d.site.eq('MOs2/3')] if d.site.eq('MOs2/3').any() else d[d.site==d.site.iloc[0]]
            fig,ax=plt.subplots()
            for name,band in d.groupby('band'):ax.scatter(band.duration_s,band.peak_uv,s=7,alpha=.45,label=name)
            ax.legend();ax.set(xlabel='Burst duration (s)',ylabel='Peak envelope (µV)');save(fig,out/'bursts.png')
    c=modules.get('connectivity')
    if c and (c/'metrics.csv').stat().st_size>50:
        d=pd.read_csv(c/'metrics.csv');d=d[d.metric=='High gamma_wpli']
        if len(d):
            labs=sorted(set(d.region)|set(d.site))
            m=pd.DataFrame(np.nan,index=labs,columns=labs)
            for r in d.itertuples():m.loc[r.region,r.site]=m.loc[r.site,r.region]=r.value
            fig,ax=plt.subplots();im=ax.imshow(m,vmin=0,vmax=1)
            ax.set(xticks=range(len(labs)),xticklabels=labs,yticks=range(len(labs)),yticklabels=labs,title='65–100 Hz wPLI · bipolar contacts')
            ax.tick_params(axis='x',labelrotation=60);fig.colorbar(im,ax=ax);save(fig,out/'connectivity.png')
    sp=modules.get('coupling')
    if sp and (sp/'phase_hist.csv').exists():
        d=pd.read_csv(sp/'phase_hist.csv')
        if len(d):
            d=d[d.unit.eq(d.unit.min())];band=d.band.iloc[0];h=d[d.band==band].sort_values('bin')
            fig,ax=plt.subplots(subplot_kw={'projection':'polar'});ax.bar(-np.pi+(h.bin+.5)*np.pi/9,h['count'],width=np.pi/9)
            ax.set_title(f'Unit {d.unit.min()} · {band} · spikes');save(fig,out/'phase.png')
