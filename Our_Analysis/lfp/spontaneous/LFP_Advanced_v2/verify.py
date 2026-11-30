"""Offline regression checks. Run with the same environment as the runner."""
import json
import tempfile
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
from coupling import ppc
from inference import pair,correct
from source import windows
from signals import spectral,dynamics,connectivity
from runner import stage,verify


def main():
    assert np.isclose(ppc(np.zeros(16)),1)
    assert np.isclose(ppc(np.arange(16)*2*np.pi/16),-1/15)
    a=np.arange(8.); b=a+10
    r=pair(a,b,np.random.default_rng(1))
    assert r['delta']==r['ci_low']==r['loo_min']==1
    assert r['p']==stats.mannwhitneyu(a,b).pvalue
    tests=correct([{'domain':'A','p':x} for x in [.01,.03,.06]])
    assert np.allclose(tests.q,[.03,.045,.06])
    trials=pd.DataFrame({'intervals_0':[0,8,16],'feedback_times':[1,9,17],'stimOn_times':[.5,8.5,16.5],'feedbackType':[1,-1,1]})
    move=np.array([[4.,5.]])
    w=windows(trials,move,'session',2,30)
    assert len(w) and ((w.end<=4)|(w.start>=5)).all() and np.allclose(w.end-w.start,2)
    with tempfile.TemporaryDirectory() as t:
        p=Path(t);log=p/'log'
        def write(o):(o/'x').write_text('ok')
        out=stage(p,'job',write,log,'test')
        assert verify(out)
        assert stage(p,'job',lambda o:1/0,log,'test')==out
        (out/'x').write_text('corrupt')
        assert not verify(out)
        assert verify(stage(p,'job',write,log,'test'))
        assert stage(p,'failed',lambda o:1/0,log,'test') is None
        fs=500.; n=1000; t=np.arange(n)/fs
        rng=np.random.default_rng(12); phases=rng.uniform(0,2*np.pi,16)[:,None]
        u=12*np.sin(2*np.pi*40*t+phases);v=12*np.sin(2*np.pi*40*t+phases+.9)
        uv=np.stack([u*.2,u,v*.2,v,np.zeros_like(u)],axis=1)+rng.normal(0,.2,(16,5,n))
        np.savez(p/'epochs.npz',uv=uv.astype('f'),good=np.ones((16,4),bool),fs=fs)
        pd.DataFrame(dict(raw=range(4),x=[0]*4,y=[0,40,180,220],site=['CP','CP','CA1','CA1'],region=['CP','CP','CA1','CA1'])).to_csv(p/'contacts.csv',index=False)
        ps=pd.DataFrame(spectral(p,p))
        q=ps[(ps.domain=='spectrum')&(ps.region=='CP')].set_index('metric').value
        assert q['Low gamma_absolute_uv2']>100*q['High gamma_absolute_uv2']
        conn=pd.DataFrame(connectivity(p,p)).set_index('metric')
        assert conn.loc['Low gamma_wpli','value']>0
        assert dynamics(p,p)
    print('Offline checks passed: phase, ranks, multiplicity, quiet windows, checkpoint recovery, calibrated tone and connectivity.')


if __name__=='__main__':main()
