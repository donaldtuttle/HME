"""Recompute all sweep statistics from the evidence, without needing HME."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS'):
    os.environ[k]='1'
import csv,hashlib,json
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
E = HERE/'evidence'
LOAD = np.arange(32,257)
def verify(ok,name):
    if not ok:
        raise ValueError(name)

def capacity(totals,n,percent=90):
    missed = totals*100 < percent*n*LOAD
    return np.where(missed.any(-1),31+missed.argmax(-1),256)

def ci(x,discrete=False):
    vals = np.percentile(x,[2.5,97.5],method='nearest' if discrete else 'linear')
    return tuple(map(int if discrete else float,vals))

def write(name,rows):
    with (E/name).open('w',encoding='utf8',newline='') as out:
        w = csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def summarize():
    lock = json.loads((E/'lock.json').read_text())
    for p,h in lock['hashes'].items():
        verify(hashlib.sha256((HERE/p).read_bytes()).hexdigest()==h,p)
    summaries,curves,deltas,checks = [],[],[],[]
    for group,first,N,seed in lock['splits']:
        if not (E/(group+'.npz')).exists():
            raise ValueError('Missing data for '+group)
        with np.load(E/(group+'.npz')) as f:
            verify(np.array_equal(f['seeds'],first+np.arange(N)),'seeds')
            cc = f['counts']
            shapes = (N,3,2,len(LOAD))
            verify(cc.shape==shapes+(3,),'counts')
            bits = np.unpackbits(f['decisions'],axis=-1)
            verify(bits.shape==shapes+(256,),'words')
            verify(np.array_equal(bits.sum(-1),cc[...,0]),'exact hits')
            verify(not (bits*(np.arange(256)[None,:]>=LOAD[:,None])).any(),'padding')
            verify(np.array_equal(cc[:,0],cc[:,1]),'paired counts')
            verify((f['field_budget']==266304).all() and (f['snapshot_bytes']==266304).all()
                   and (f['packed_budget']==250656).all(),'budget')
            mismatch = int(np.sum(bits[:,0]!=bits[:,1]))
            wrong_hashes = int(np.sum(f['sign_sha256'][:,0]!=f['sign_sha256'][:,1]))
            verify(mismatch==0 and wrong_hashes==0,'prediction parity')
            checks.append(dict(split=group,banks=N,word_decisions=2*N*int(LOAD.sum()),
                               word_disagreements=mismatch,sign_digest_disagreements=wrong_hashes,
                               sign_predictions=128*N*int(LOAD.sum()),field_bytes=int(f['field_budget'].max()),
                               packed_bytes=int(f['packed_budget'].max()),max_instance_bytes=int(f['instance_bytes'].max()),
                               mean_B_over_A=float(f['B_over_A'].mean()),min_B_over_A=float(f['B_over_A'].min())))
            del bits
        draws = np.random.default_rng(seed).integers(N,size=(10000,N))
        weights = np.zeros((10000,N))
        np.add.at(weights,(np.arange(10000)[:,None],draws),1)
        for q,cue in enumerate(lock['cues']):
            caps,bootcaps = [],[]
            for j,method in enumerate(lock['models']):
                cnt = cc[:,j,q]
                x,y,s = cnt.sum(0).T
                pooled = s.sum()/(64*N*LOAD.sum())
                verify(.47<=pooled<=.53,'shift control')
                boot = weights@cnt[:,:,0]
                cap = int(capacity(x,N))
                bc = capacity(boot,N)
                caps.append(cap)
                bootcaps.append(bc)
                l,h = ci(bc,True)
                t = 171-32
                ll,hh = ci(boot[:,t]/(N*171))
                summaries.append(dict(split=group,cue=cue,method=method,cap90=cap,low=l,high=h,
                                      cap95=int(capacity(x,N,95)),cap50=int(capacity(x,N,50)),
                                      later_passes=int(((LOAD>cap)&(10*x>=9*N*LOAD)).sum()),
                                      hits171=x[t],queries171=N*171,rate171=x[t]/(N*171),rate171_low=ll,
                                      rate171_high=hh,bit171=y[t]/(64*N*171),rate172=x[t+1]/(172*N),
                                      pooled_shift_bit=pooled))
                for i,n in enumerate(LOAD):
                    curves.append(dict(split=group,cue=cue,method=method,load=n,correct=x[i],
                                       words=n*N,recall=x[i]/(n*N),bit_accuracy=y[i]/(n*N*64),
                                       shifted_bit_accuracy=s[i]/(n*N*64)))
            for b in (1,2):
                lo,hi = ci(bootcaps[0]-bootcaps[b],True)
                deltas.append(dict(split=group,cue=cue,contrast='revised minus '+lock['models'][b],
                                   delta=caps[0]-caps[b],low=lo,high=hi))
    write('summary.csv',summaries)
    write('curves.csv',curves)
    write('comparisons.csv',deltas)
    write('parity.csv',checks)
    passes = [r['cap90']>=171 for r in summaries if r['method']=='revised' and r['cue']=='noisy']
    print('Noisy capacity requirement on both sweeps:',all(passes))
    print((E/'summary.csv').read_text())

if __name__=='__main__':
    summarize()
