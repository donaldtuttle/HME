"""One supplemental fixed-size replication after observing the sweep uncertainty.

2048 disjoint banks with unchanged methods at loads 170, 171 and 172. No optional
stopping, no pooling with earlier sweeps. Only noisy cues, whole-bank bootstrap.
"""
from benchmark import (bank,check,sha,dump,E,HERE,phase,RevisedField,apply,
                       PackedReal,real_phase,audit,score)
from concurrent.futures import ProcessPoolExecutor
import hashlib,json,os,sys,time
import numpy as np

N,FIRST,BOOT = 2048,142530000,91823024

def path(seed,field):
    k,v,q,_ = bank(seed)
    obj = RevisedField() if field else PackedReal()
    cues = (phase if field else real_phase)(q[:172])
    digest = hashlib.sha256()
    hits = []
    decisions = []
    for i in range(172):
        obj.write(k[i],v[i])
        n = i+1
        if n<170:
            continue
        if field:
            audit(obj,n)
            pred = apply(obj.fit(),cues[:n])
        else:
            check(obj.nbytes()==250656,'packed')
            pred = cues[:n]@obj.fit().T
        a,b,c = score(pred,v[:n])
        hits.append(a)
        decisions.append(b)
        digest.update(c)
    return np.stack(hits),np.stack(decisions),digest.hexdigest()

def run(seed):
    f = path(seed,True)
    p = path(seed,False)
    return np.stack([f[0],p[0]]),np.stack([f[1],p[1]]),[f[2],p[2]]

def summarize():
    with np.load(E/'boundary.npz') as data:
        check(np.array_equal(data['seeds'],FIRST+np.arange(N)),'seeds')
        c,d,h = data['counts'],data['decisions'],data['hashes']
        check(np.array_equal(d[:,0],d[:,1]) and np.array_equal(c[:,0],c[:,1]),'decisions')
        check(np.array_equal(h[:,0],h[:,1]),'signs')
        check(np.array_equal(np.unpackbits(d,axis=-1).sum(-1),c[:,:,:,0]),'internal counts')
    counts = c[:,0,:,0]
    rng = np.random.default_rng(BOOT)
    resamples = np.vstack([counts[rng.integers(N,size=(100,N))].sum(1) for _ in range(100)])
    report = dict(banks=N,words_per_method=int(N*sum(range(170,173))),sign_hash_disagreements=0,loads={})
    for j,n in enumerate(range(170,173)):
        total = N*n
        raw = int(counts[:,j].sum())
        lower,upper = np.percentile(resamples[:,j]/total,[2.5,97.5])
        report['loads'][n] = dict(hits=raw,words=total,rate=raw/total,lo=float(lower),hi=float(upper))
    dump(E/'boundary.json',report)
    print(report)

if __name__=='__main__':
    if '--rescore' not in sys.argv:
        design = json.loads((E/'lock.json').read_text())
        check(all(sha(HERE/f)==v for f,v in design['hashes'].items()),'prerequisite')
        plan = dict(banks=N,seeds=[FIRST,FIRST+N-1],loads=[170,171,172],bootstrap=BOOT,
                    sha256=sha(HERE/'boundary.py'),prior_lock=sha(E/'lock.json'),
                    reason='After the full sweeps the 171 intervals included 90 percent. Test once with fixed N and report independently.')
        dump(E/'boundary_plan.json',plan)
        t = time.perf_counter()
        out = []
        with ProcessPoolExecutor(max_workers=int(os.getenv('JOBS','7'))) as pool:
            for j,row in enumerate(pool.map(run,range(FIRST,FIRST+N),chunksize=4)):
                out.append(row)
                if (j+1)%256==0:
                    print(j+1,'banks',round(time.perf_counter()-t,2),'s',flush=True)
        counts,decisions,hashes = zip(*out)
        check(sha(HERE/'boundary.py')==plan['sha256'],'boundary design')
        np.savez_compressed(E/'boundary.npz',seeds=np.arange(FIRST,FIRST+N),counts=np.stack(counts),
                            decisions=np.stack(decisions),hashes=np.array(hashes))
    summarize()
