"""One-command entry point for the release-pinned reanalysis."""
import argparse
from collections import Counter
import contextlib
import fcntl
from importlib.metadata import version
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import time
import traceback
import numpy as np
import pandas as pd

import acquire
import contamination
import coupling
import figures
import focus
import legacy
import signals
from inference import GROUPS,KEY,analyze
from source import Source

HERE=Path(__file__).resolve().parent
COLUMNS=['domain','region','site','metric','value']
MODULES=['spectral','dynamics','connectivity','coupling','contamination']


def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1<<20),b''):h.update(block)
    return h.hexdigest()


def verify(p):
    try:
        files=json.loads((p/'_complete.json').read_text())
        return bool(files) and all((p/f).is_file() and digest(p/f)==s for f,s in files.items())
    except (FileNotFoundError,ValueError,OSError):return False


def event(log,**record):
    with log.open('a',encoding='utf8') as f:f.write(json.dumps({'utc':pd.Timestamp.now('UTC').isoformat(),**record},default=str)+'\n')


def stage(parent,name,fn,log,identity):
    parent.mkdir(parents=True,exist_ok=True)
    dest=parent/name
    if verify(dest):return dest
    tmp=Path(tempfile.mkdtemp(prefix='.'+name+'-',dir=parent))
    try:
        fn(tmp)
        files={str(p.relative_to(tmp)):digest(p) for p in tmp.rglob('*') if p.is_file()}
        (tmp/'_complete.json').write_text(json.dumps(files,sort_keys=True))
        if dest.exists():dest.rename(parent/(name+'.invalid.'+str(time.time_ns())))
        tmp.rename(dest)
        event(log,record=identity,module=name,status='complete')
        return dest
    except Exception as e:
        event(log,record=identity,module=name,status='failed',reason=type(e).__name__+': '+str(e),trace=traceback.format_exc())
        return None
    finally:
        if tmp.exists():shutil.rmtree(tmp)


def full(args):
    root=args.legacy.resolve()
    subs=pd.read_csv(HERE/'snapshot'/'subjects.csv')
    paths=[root/g/'processing'/f'{g}_LFP_inventory.csv' for g in GROUPS]
    inventory=pd.concat(map(pd.read_csv,paths),ignore_index=True)
    public=pd.read_csv(HERE/'snapshot'/'release_insertions.csv')
    identifiers=['pid','eid','probe']
    if set(map(tuple,inventory[identifiers].values))!=set(map(tuple,public[identifiers].values)):
        raise ValueError('Historical inventory differs from released project insertions')
    if inventory.pid.duplicated().any():raise ValueError('Duplicate insertion UUID')
    inventory=inventory.rename(columns={'genotype':'old_group'}).merge(subs[['subject','genotype']],on='subject',how='left',validate='many_to_one')
    code={p.name:digest(p) for p in HERE.glob('*.py')}
    inputs={str(p.relative_to(root)):digest(p) for p in list(root.glob('*/processing/*csv'))+list(root.glob('genotype_comparison/*/*statistics.csv'))}
    config=dict(code=code,inputs=inputs,subjects_sha=digest(HERE/'snapshot'/'subjects.csv'),windows=args.windows,lengths=args.lengths,
                scope=args.scope,packages={k:version(k) for k in ('numpy','pandas','scipy','iblatlas','fooof','PyWavelets','statsmodels','ibl-neuropixel')})
    key=hashlib.sha256(json.dumps(config,sort_keys=True).encode()).hexdigest()[:12]
    run=args.out.resolve()/('run_'+args.scope+'_'+key)
    if run==root or run in root.parents:raise ValueError('Invalid output path')
    run.mkdir(parents=True,exist_ok=True)
    lock=(run/'.lock').open('w')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:raise RuntimeError('This configuration is already running')
    log=run/'processing.jsonl'
    (run/'configuration.json').write_text(json.dumps(config,indent=2))
    def history(o):
        legacy.run(root,o,subs);focus.run(root,o,subs);figures.legacy_figures(o)
    hist=stage(run,'legacy',history,log,'cohort')
    if args.scope=='motor':
        from motor import run as motor_run
        try:return motor_run(args,root,inventory,run,log,stage)
        finally:lock.close()
    chosen=inventory
    audit_pids=[]
    for g in GROUPS:
        d=pd.read_csv(root/g/'processing'/f'{g}_LFP_insertion_results.csv')
        audit_pids.append(d[d.subregion.eq('MOs2/3')].pid.min())
    if args.scope=='pilot':
        chosen=inventory[inventory.pid.isin(audit_pids)]
    if args.scope=='legacy':chosen=inventory.iloc[:0]
    chosen.to_csv(run/'planned.csv',index=False)
    products=[];flow=[]
    args.cache.mkdir(parents=True,exist_ok=True)
    for row in chosen.sort_values('pid').itertuples():
        src=None
        cache_tmp=tempfile.TemporaryDirectory(dir=args.cache)
        def getsrc():
            nonlocal src
            if src is None:src=Source(cache_tmp.name)
            return src
        if row.pid in audit_pids:
            from replay import replay
            stage(run/'insertions'/row.pid,'legacy_replay',lambda o:replay(getsrc(),row,root,o),log,row.pid)
        for length in args.lengths:
            pid=row.pid;tag=f'{pid}/{length:g}s'
            target=run/'insertions'/pid/f'{length:g}s'
            def extract(o):acquire.acquire(getsrc(),row,o,args.windows,length)
            acq=stage(target,'acquisition',extract,log,tag)
            if acq is None:
                flow.append(dict(pid=pid,length=length,module='acquisition',status='failed',n_windows=0))
                continue
            win=pd.read_csv(acq/'windows.csv');missing=json.loads((acq/'window_errors.json').read_text())
            flow.append(dict(pid=pid,length=length,module='acquisition',status='partial windows' if missing else 'complete',n_windows=len(win)))
            modules={}
            for name in MODULES:
                def do(o):
                    if name=='coupling':rows=coupling.coupling(getsrc(),row,acq,o,root)
                    elif name=='contamination':rows=contamination.test(getsrc(),row,acq,o)
                    else:rows=getattr(signals,name)(acq,o)
                    pd.DataFrame(rows,columns=COLUMNS).to_csv(o/'metrics.csv',index=False)
                dest=stage(target,name,do,log,tag)
                if dest is None:
                    flow.append(dict(pid=pid,length=length,module=name,status='failed',n_windows=len(win)));continue
                modules[name]=dest
                metrics=pd.read_csv(dest/'metrics.csv')
                flow.append(dict(pid=pid,length=length,module=name,status='complete' if len(metrics) else 'no eligible endpoints',n_windows=len(win)))
                if len(metrics) and pd.notna(row.genotype):
                    products.append(metrics.assign(pid=pid,eid=row.eid,subject=row.subject,genotype=row.genotype,length=length))
            # Rebuild per-insertion figures if a formerly missing module has recovered.
            figkey=hashlib.sha256(''.join(digest(v/'_complete.json') for v in modules.values()).encode()).hexdigest()[:8]
            stage(target,'figures_'+figkey,lambda o:figures.raw_figures(acq,modules,o),log,tag)
        cache_tmp.cleanup()
        print(f'Processed {pid} ({row.subject})',flush=True)
    # Immutable summary generation, including failures and actual denominators.
    summary=Path(tempfile.mkdtemp(prefix='summary_',dir=run))
    flow=pd.DataFrame(flow,columns=['pid','length','module','status','n_windows'])
    flow.to_csv(summary/'module_flow.csv',index=False)
    if products:
        insertion=pd.concat(products,ignore_index=True)
        insertion['domain']=insertion.domain+'_'+insertion.length.map(lambda x:f'{x:g}s')
        insertion.to_csv(summary/'insertion_metrics.csv.gz',index=False)
        stats=insertion.groupby(['subject','genotype']+KEY,as_index=False).value.median()
        stats.to_csv(summary/'animal_metrics.csv.gz',index=False)
        analyze(stats,summary)
    if products:
        from qc_summary import summarize
        stage(summary,'behavior_reference_qc',lambda o:summarize(run,o),log,'cohort')
    from report import write_report
    write_report(summary,hist,flow,chosen,args.scope)
    (run/'latest_summary.txt').write_text(summary.name)
    print(summary,flush=True)
    lock.close()
    return run


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--legacy',type=Path,default=HERE.parent)
    parser.add_argument('--out',type=Path,default=HERE/'runs')
    parser.add_argument('--cache',type=Path,default=Path(tempfile.gettempdir())/'ibl-lfp-release-cache')
    parser.add_argument('--scope',choices=['all','pilot','legacy','motor'],default='all')
    parser.add_argument('--jobs',type=int,choices=range(1,9),default=4)
    parser.add_argument('--windows',type=int,default=30)
    parser.add_argument('--lengths',nargs='+',type=float,default=[2.,4.])
    args=parser.parse_args()
    if args.windows<1 or any(t<1 for t in args.lengths) or len(set(args.lengths))!=len(args.lengths):
        parser.error('Window count must be positive and durations must be unique and at least 1 s.')
    full(args)
