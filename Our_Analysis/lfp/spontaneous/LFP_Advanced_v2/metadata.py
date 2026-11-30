"""Refresh public study metadata into a new snapshot directory."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd
from source import HOST,Source,request


def refresh(out):
    out.mkdir(parents=True,exist_ok=False)
    api=Source(out/'cache')
    params={'django':'session__projects__name,angelaki_mouseASD','limit':400}
    url=HOST+'/insertions';records=[]
    while url:
        r=request('GET',url,headers=api.headers,params=params).json()
        records.extend(r['results']);url=r.get('next');params=None
    ins=pd.DataFrame([dict(pid=r['id'],eid=r['session'],probe=r['name'],subject=r['session_info']['subject']) for r in records])
    ins[['pid','eid','probe']].sort_values('pid').to_csv(out/'release_insertions.csv',index=False)
    lines={'CSP':'Cntnap2','SHANK3':'Shank3B','C57BL/6J':'WT','B6.129P2-Fmr1<tm1Cgr>/J':'Fmr1'}
    def subject(s):
        url=HOST+'/subjects/'+s;r=request('GET',url,headers=api.headers).json()
        return dict(subject=s,line=r['line'],strain=r['strain'],alleles=r['genotype'],sex=r['sex'],litter=r['litter'],
                    birth_date=r['birth_date'],projects=r['projects'],id=r['id'],genotype=lines.get(r['line']),source=url)
    with ThreadPoolExecutor(max_workers=4) as pool: subs=list(pool.map(subject,sorted(ins.subject.unique())))
    pd.DataFrame(subs).to_csv(out/'subjects.csv',index=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('out',type=Path);refresh(p.parse_args().out)
