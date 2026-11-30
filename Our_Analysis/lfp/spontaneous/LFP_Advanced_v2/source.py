"""Public Alyx catalogue and byte-range LF reader. Use physical file channel indices."""
import fnmatch
import hashlib
import json
import os
from pathlib import Path
import time
import threading
import zlib
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import requests
import spikeglx
from iblatlas.regions import BrainRegions
from inference import seed

HOST='https://openalyx.internationalbrainlab.org'
TAG='2025_Q3_Noel_et_al_Autism'
REGIONS=('DG','CA1','CA3','SUB','VISp','MOs','CP','MRN','APN')


def request(method,url,**kw):
    for attempt in range(4):
        try:
            r=requests.request(method,url,timeout=(12,45),**kw)
            r.raise_for_status()
            return r
        except requests.RequestException as e:
            if e.response is not None and e.response.status_code not in (408,429,500,502,503,504):
                raise
            if attempt==3: raise
            time.sleep(2**attempt)


class Source:
    _auth_lock=threading.Lock()
    _public_token=None

    def __init__(self,cache):
        self.cache=Path(cache)
        self.cache.mkdir(parents=True,exist_ok=True)
        with Source._auth_lock:
            if Source._public_token is None:
                auth=request('POST',HOST+'/auth-token',data={'username':'intbrainlab','password':'international'})
                Source._public_token=auth.json()['token']
        self.headers={'Authorization':'Token '+Source._public_token,'Accept':'application/json'}

    def catalogue(self,eid):
        cache=self.cache/(eid+'.json')
        if cache.exists(): return json.loads(cache.read_text())
        url=HOST+'/datasets'
        params={'session':eid,'limit':1000}
        rows=[]
        while url:
            response=request('GET',url,headers=self.headers,params=params).json()
            params=None
            rows.extend(response if isinstance(response,list) else response['results'])
            url=None if isinstance(response,list) else response.get('next')
        rows=[r for r in rows if r['public'] and TAG in r['tags']]
        if not rows: raise ValueError('No datasets in the named public release')
        temp=cache.with_suffix('.part')
        temp.write_text(json.dumps(rows)); temp.replace(cache)
        return rows

    def file(self,r):
        uid=r['url'].split('/')[-1]
        path=self.cache/uid/r['name']
        def valid(p):
            return p.exists() and p.stat().st_size==r['file_size'] and (not r['hash'] or hashlib.md5(p.read_bytes()).hexdigest()==r['hash'])
        if not valid(path):
            path.parent.mkdir(parents=True,exist_ok=True)
            tmp=path.with_suffix('.part')
            tmp.write_bytes(request('GET',public_url(r)).content)
            if not valid(tmp): raise IOError('Short download or MD5 mismatch for '+r['name'])
            tmp.replace(path)
        return path


def public_url(r):
    urls=[x['data_url'] for x in r['file_records'] if x['exists'] and x.get('data_url') and 'amazonaws.com/' in x['data_url']]
    if len(urls)!=1: raise ValueError('No unique released S3 file for '+r['name'])
    return urls[0]


def pick(rows,col,name,rev=None):
    matches=[r for r in rows if r['collection']==col and fnmatch.fnmatchcase(r['name'],name) and (rev is None or r['revision']==rev)]
    if len(matches)>1 and rev is None: matches=[r for r in matches if r['default_dataset']]
    if len(matches)!=1: raise ValueError(f'Missing or ambiguous {col}/{name} revision={rev}')
    return matches[0]


def map_channels(src,cat,probe,reader):
    prefix='alf/'+probe
    candidates=[r for r in cat if r['collection'].split('/')[:2]==prefix.split('/') and r['name'] in ('channels.brainLocationIds_ccf_2017.npy','electrodeSites.brainLocationIds_ccf_2017.npy')]
    groups=[]; audit=[]
    geom=reader.geometry
    xy_phys=np.c_[geom['x'],geom['y']]
    def get(r): return np.load(src.file(r))
    for r in candidates:
        obj=r['name'].split('.')[0]
        try:
            ids=get(r).ravel()
            xy=get(pick(cat,r['collection'],obj+'.localCoordinates.npy',r['revision']))
            if xy.shape!=(len(ids),2): raise ValueError('ALF coordinate length mismatch')
            lookup={tuple(x):i for i,x in enumerate(xy_phys)}
            if len(lookup)!=len(xy_phys) or len(set(map(tuple,xy)))!=len(xy): raise ValueError('Ambiguous coordinates')
            raw=np.array([lookup[tuple(x)] for x in xy])
            if obj=='channels':
                explicit=get(pick(cat,r['collection'],'channels.rawInd.npy',r['revision'])).ravel()
                if not np.array_equal(raw,explicit): raise ValueError('rawInd disagrees with physical LF geometry')
            table=pd.DataFrame({'raw':raw,'atlas':ids,'x':xy[:,0],'y':xy[:,1]})
            groups.append((r,table))
            audit.append([r['collection'],r['revision'],obj,'verified',len(raw)])
        except (KeyError,ValueError) as exc:
            audit.append([r['collection'],r['revision'],obj,str(exc),0])
    if not groups: raise ValueError('No verified geometry '+str(audit))
    preferred=[g for g in groups if g[0]['default_dataset']] or groups
    preferred.sort(key=lambda g:(not g[0]['name'].startswith('channels.'),g[0]['collection'],g[0]['revision']))
    ref=preferred[0][1].copy()
    for _,alt in preferred[1:]:
        common=ref.merge(alt,on='raw')
        if (common.atlas_x!=common.atlas_y).any(): raise ValueError('Conflicting released default atlas labels')
    ref['site']=BrainRegions().id2acronym(ref.atlas.values)
    def parent(s):
        for name in REGIONS:
            ext=s[len(name):]
            if s==name or (s.startswith(name) and ext and (ext[0].isdigit() or ext[0]=='-')): return name
    ref['region']=ref.site.map(parent)
    return ref.dropna(subset=['region']).sort_values('raw'),audit


def windows(trials,moves,eid,length,limit):
    trials=trials.sort_values('intervals_0').reset_index(drop=True)
    if not np.isfinite(moves).all() or np.any(moves[:,1]<moves[:,0]): raise ValueError('Invalid wheel intervals')
    segments=[]
    for i in range(len(trials)-1):
        feedback=trials.feedback_times[i]; a=feedback+.5; b=trials.stimOn_times[i+1]-.5
        if not np.isfinite([a,b]).all() or b-a<length: continue
        for l,h in sorted(moves[(moves[:,0]<b)&(moves[:,1]>a)].tolist()):
            if l-a>=length: segments.append((a,l,i))
            a=max(a,h)
        if b-a>=length: segments.append((a,b,i))
    if not segments: return pd.DataFrame(columns=['start','end','trial','feedback_type','after_feedback_s'])
    rng=np.random.default_rng(seed((eid,length)))
    rows=[]
    for idx in rng.permutation(len(segments))[:limit]:
        a,b,i=segments[idx]; t=rng.uniform(a,max(a,b-length))
        rows.append((t,t+length,i,trials.feedbackType[i],t-trials.feedback_times[i]))
    return pd.DataFrame(sorted(rows),columns=['start','end','trial','feedback_type','after_feedback_s'])


class Raw:
    def __init__(self,src,cat,probe):
        col='raw_ephys_data/'+probe
        def file(pat): return src.file(pick(cat,col,pat))
        self.reader=spikeglx.Reader(file('*.lf.meta'),sort=False)
        self.fs=self.reader.fs
        self.scale=self.reader.sample2volts[:self.reader.nc-self.reader.nsync]*1e6
        ap=spikeglx.Reader(file('*.ap.meta'),sort=False)
        self.apfs=ap.fs
        if ap.meta.get('imDatPrb_sn')!=self.reader.meta.get('imDatPrb_sn') or not ap.meta.get('imDatPrb_sn'):
            raise ValueError('AP and LF probe serials disagree or missing')
        import re
        physical=lambda m,band: list(map(int,re.findall(r'\('+band+r'(\d+);',str(m.get('snsChanMap','')))))
        if physical(ap.meta,'AP')!=list(range(len(self.scale))) or physical(self.reader.meta,'LF')!=list(range(len(self.scale))):
            raise ValueError('Unverified AP-to-LF physical channel order')
        if not any(k in ap.meta for k in ('snsShankMap','snsGeomMap')):
            raise ValueError('AP header lacks physical shank geometry')
        self.reader.geometry=ap.geometry
        self.sync=np.load(file('_spikeglx_*.timestamps.npy'))
        if self.sync.ndim!=2 or self.sync.shape[1]!=2 or not np.all(np.diff(self.sync,axis=0)>0): raise ValueError('Invalid clock transform')
        self.meta=json.loads(file('*.lf.ch').read_text())
        self.bin=pick(cat,col,'*.lf.cbin')
        self.url=public_url(self.bin)
        if self.meta['n_channels']!=self.reader.nc or not np.isclose(self.meta['sample_rate'],self.fs) or self.meta['chunk_offsets'][-1]!=self.bin['file_size']:
            raise ValueError('LF compression header and metadata disagree')

    def samples(self,start,end):
        times=self.sync[:,1]; ap=self.sync[:,0]
        if start<times[0] or end>times[-1]: raise ValueError('Window outside synchronization support')
        s0,s1=np.rint(np.interp([start,end],times,ap)*self.fs/self.apfs).astype(int)
        count=round((end-start)*self.fs)
        if abs(s1-s0-count)>2: raise ValueError('Unexpected clock drift')
        bound=np.asarray(self.meta['chunk_bounds'])
        if s0<bound[0] or s0+count>bound[-1]: raise ValueError('Window outside LF stream')
        a,b=np.searchsorted(bound,[s0,s0+count-1],side='right')-1
        offsets=self.meta['chunk_offsets']; lo=offsets[a]; hi=offsets[b+1]-1
        with request('GET',self.url,headers={'Range':f'bytes={lo}-{hi}'},stream=True) as response:
            if response.status_code!=206 or response.headers.get('Content-Range')!=f'bytes {lo}-{hi}/{self.bin["file_size"]}':
                raise IOError('Server did not honor the exact requested range')
            body=response.content
        if len(body)!=hi-lo+1: raise IOError('Truncated byte range')
        chunks=[]
        for j in range(a,b+1):
            part=zlib.decompress(body[offsets[j]-lo:offsets[j+1]-lo])
            v=np.frombuffer(part,dtype=self.meta['dtype']).reshape(bound[j+1]-bound[j],self.reader.nc,order=self.meta['chunk_order'])
            for axis,flag in [(1,'do_spatial_diff'),(0,'do_time_diff')]:
                if self.meta[flag]: v=v.cumsum(axis=axis,dtype=v.dtype)
            chunks.append(v)
        v=np.concatenate(chunks)[s0-bound[a]:s0-bound[a]+count,:len(self.scale)]
        # Explicit file order, excluding sync columns. Volt/count from each channel's LF metadata.
        return v.astype(np.float32)*self.scale.astype(np.float32),s0
