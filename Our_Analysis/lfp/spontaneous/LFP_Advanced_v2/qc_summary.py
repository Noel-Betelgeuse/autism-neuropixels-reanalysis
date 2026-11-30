"""MOs2/3 behavioral and reference diagnostics, retaining one estimate per mouse."""
import json
import numpy as np
import pandas as pd
from scipy import signal
from inference import GROUPS,KEY,analyze
from signals import load,mask


def summarize(run,out):
    plan=pd.read_csv(run/'planned.csv').set_index('pid')
    by_window=[]; by_insertion=[]
    for a in sorted((run/'insertions').glob('**/acquisition')):
        if not (a/'_complete.json').exists():continue
        rel=a.relative_to(run/'insertions').parts
        if len(rel)>2 and rel[1]!='2s':continue
        pid=rel[0];r=plan.loc[pid]
        x,ref,good,fs,sites=load(a);indices=sites.index[sites.site=='MOs2/3'].to_numpy()
        if not len(indices):continue
        w=pd.read_csv(a/'windows.csv')
        cal=json.loads((a/'calibration.json').read_text())
        highest=sites.raw.to_numpy()[indices]>=len(cal['uv_per_count'])-15
        v=x[:,indices];g=good[:,indices];keep=mask(v,g);errors=w.feedback_type.eq(-1).to_numpy()
        header=dict(pid=pid,subject=r.subject,genotype=r.genotype,region='MOs',site='MOs2/3')
        whole={}
        for reference,wave in [('native',v),('median_ref',v-ref)]:
            f,s=signal.periodogram(wave,fs,window='hann',detrend='linear',axis=-1)
            use=(65<=f)&(f<=100);pw=np.trapezoid(s[:,:,use],f[use],axis=-1)
            def estimate(valid):
                retained=valid.any(axis=0)
                if not retained.any():return np.nan
                return np.median(np.sum(np.where(valid[:,retained],pw[:,retained],0),axis=0)/valid[:,retained].sum(axis=0))
            whole[reference]=estimate(keep)
            if errors.sum()>=3:
                by_insertion.append(dict(**header,domain='post_error_'+reference,metric='High gamma_absolute_uv2',value=estimate(keep&errors[:,None])))
            if reference=='native':
                by_insertion.append(dict(**header,domain='motor_excluding_upper15',metric='High gamma_absolute_uv2',value=estimate(keep&~highest)))
                for i,t in w.iterrows():
                    by_window.append(dict(**header,window=i,feedback=t.feedback_type,delay=t.after_feedback_s,lf_start=t.lf_start_session,
                         n_contacts=len(indices),upper15_contacts=highest.sum(),valid_before_tukey=g[i].sum(),valid_after_tukey=keep[i].sum(),
                         native_power_median=np.nanmedian(np.where(g[i],pw[i],np.nan))))
        if min(whole.values())>0:
            by_insertion.append(dict(**header,domain='reference_response',metric='log2_median_ref_over_native',
                                 value=np.log2(whole['median_ref']/whole['native'])))
    if by_window:pd.DataFrame(by_window).to_csv(out/'behavior_contact_windows.csv',index=False)
    if by_insertion:
        insertions=pd.DataFrame(by_insertion);insertions.to_csv(out/'insertion_diagnostics.csv',index=False)
        mice=insertions[insertions.genotype.isin(GROUPS)].groupby(['subject','genotype']+KEY,as_index=False).value.median()
        mice.to_csv(out/'animal_diagnostics.csv',index=False);analyze(mice,out)
