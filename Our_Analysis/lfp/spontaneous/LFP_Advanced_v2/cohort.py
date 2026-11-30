"""Analyze validated raw insertion checkpoints from the motor sensitivity cohort."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
from pathlib import Path
import tempfile
import numpy as np
import pandas as pd
import signals
import coupling
import contamination
from figures import raw_figures,save,COLORS
from inference import analyze,GROUPS
from source import Source


def summarize(parent,root,cache,jobs=3):
    from runner import stage,verify,digest,COLUMNS
    from report import write_report
    planned=pd.read_csv(parent/'planned.csv')
    log=parent/'processing.jsonl'
    stamp=hashlib.sha256(''.join(digest(p) for p in sorted(Path(__file__).parent.glob('*.py'))).encode()).hexdigest()[:12]
    def worker(row):
        p=parent/'insertions'/row.pid
        a=p/'acquisition'
        if not verify(a):
            return [],[dict(pid=row.pid,length=2,module='acquisition',status='failed',n_windows=0)],None
        n=len(pd.read_csv(a/'windows.csv'))
        base=p/('advanced_'+stamp)
        flow=[dict(pid=row.pid,length=2,module='acquisition',status='complete',n_windows=n)]
        tables=[];modules={}
        with tempfile.TemporaryDirectory(dir=cache) as tmp:
            src=None
            for name in ['spectral','dynamics','connectivity','coupling','contamination']:
                def calc(out):
                    nonlocal src
                    if name in ['coupling','contamination'] and src is None:src=Source(tmp)
                    if name=='coupling':values=coupling.coupling(src,row,a,out,root)
                    elif name=='contamination':values=contamination.test(src,row,a,out)
                    else:values=getattr(signals,name)(a,out)
                    pd.DataFrame(values,columns=COLUMNS).to_csv(out/'metrics.csv',index=False)
                d=stage(base,name,calc,log,row.pid)
                status='failed'
                if d:
                    modules[name]=d
                    df=pd.read_csv(d/'metrics.csv')
                    status='complete' if len(df) else 'no eligible endpoints'
                    if len(df):
                        tables.append(df.assign(subject=row.subject,genotype=row.genotype,pid=row.pid))
                flow.append(dict(pid=row.pid,length=2,module=name,status=status,n_windows=n))
        return tables,flow,(a,modules)
    with ThreadPoolExecutor(max_workers=jobs) as pool:results=list(pool.map(worker,planned.itertuples()))
    summary=Path(tempfile.mkdtemp(prefix='cohort_summary_',dir=parent))
    flow=pd.DataFrame([s for _,ff,_ in results for s in ff])
    flow.to_csv(summary/'module_flow.csv',index=False)
    arrays=[t for tt,_,_ in results for t in tt]
    if arrays:
        data=pd.concat(arrays,ignore_index=True)
        data['domain']+='_2s'
        data.to_csv(summary/'insertion_metrics.csv.gz',index=False)
        data=data[data.genotype.isin(GROUPS)]
        data.to_csv(summary/'animal_metrics.csv.gz',index=False)
        analyze(data,summary)
    # Serial figure rendering avoids concurrent pyplot state.
    examples=summary/'examples';examples.mkdir()
    curves=[]
    for row,(_,_,result) in zip(planned.itertuples(),results):
        if result is None:continue
        a,mods=result
        if 'spectral' in mods and pd.notna(row.genotype):
            d=pd.read_csv(mods['spectral']/'curves.csv');d=d[d.site=='MOs2/3']
            curves.append(d.assign(subject=row.subject,genotype=row.genotype))
        dest=examples/row.old_group
        if not dest.exists():
            dest.mkdir();raw_figures(a,mods,dest)
            (dest/'pid.txt').write_text(row.pid)
    if curves:
        from matplotlib import pyplot as plt
        d=pd.concat(curves);d.to_csv(summary/'motor_spectra.csv.gz',index=False)
        fig,ax=plt.subplots(figsize=(6.5,4))
        for group,color in zip(GROUPS,COLORS):
            sub=d[d.genotype==group]
            if sub.empty:continue
            q=sub.groupby('hz').psd_uv2_hz.quantile([.25,.5,.75]).unstack()
            ax.plot(q.index,q[.5],label=f'{group} (n={sub.subject.nunique()})',color=color)
            ax.fill_between(q.index,q[.25],q[.75],color=color,alpha=.13)
        ax.set(xscale='log',yscale='log',xlabel='Frequency (Hz)',ylabel='PSD (µV²/Hz)',title='MOs2/3 animal medians and interquartile ranges')
        ax.legend();save(fig,summary/'four_line_spectra.png')
    write_report(summary,parent/'legacy',flow,planned,'one-insertion-per-mouse motor cohort')
    (parent/'latest_advanced_summary.txt').write_text(summary.name)
    return summary
