"""Frozen paired benchmark. Scores and digests are evaluator outputs only."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS'):
    os.environ[k]='1'
from concurrent.futures import ProcessPoolExecutor
import hashlib,json,platform,time
import numpy as np
from field import (RevisedField,phase,unpack,apply,RHO,OLD_RHO,BUDGET,HERE,PINS)

E = HERE/'evidence'
SPLITS = [('archive',82530000,128,91823021),('fresh',102530000,256,91823023)]
LOADS = np.arange(32,257)
MODELS = ('revised','packed','original')
CUES = ('noisy','clean')

def check(test,what):
    if not test:
        raise AssertionError(what)

def dump(path,d):
    path.write_text(json.dumps(d,indent=2,sort_keys=True)+'\n',encoding='utf8')

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def bank(seed):
    def unit(a):
        return a/np.linalg.norm(a,axis=1,keepdims=True)
    rng = np.random.default_rng(seed)
    x = unit(rng.normal(size=(256,64)))
    values = 2.*rng.integers(2,size=(256,64))-1.
    noisy = unit(x+rng.normal(scale=.0125,size=x.shape))
    return 8*x,values,16*noisy,16*x

def real_phase(x):
    # Independent real map including direct cos/sin evaluations.
    k = 8*(x/np.linalg.norm(x,axis=-1,keepdims=True))
    mixed = (k[...,:33]+k[...,(np.arange(33)-17)%64])/np.sqrt(2.)
    theta = 1.25*np.concatenate((k,mixed),axis=-1)
    return np.concatenate((np.cos(theta),np.sin(theta)),axis=-1)

class PackedReal:
    __slots__ = ('sym','cross','n')
    def __init__(self):
        self.sym = np.zeros(194*195//2)
        self.cross = np.zeros((64,194))
        self.n = np.zeros(1,dtype=np.uint64)
    def write(self,key,v):
        x = real_phase(key)
        self.sym += np.outer(x,x)[np.triu_indices(194)]
        self.cross += v[:,None]*x
        self.n[0] += 1
    def fit(self):
        i,j = np.triu_indices(194)
        g = np.empty((194,194))
        g[i,j] = g[j,i] = self.sym
        g.flat[::195] += RHO*int(self.n[0])/2
        return np.linalg.solve(g,self.cross.T).T
    def nbytes(self):
        return sum(getattr(self,k).nbytes for k in self.__slots__)

def audit(obj,n):
    d = obj.storage_report()
    check(obj._field.flags.owndata and obj._control.flags.owndata and obj._engine is None,'ownership')
    check(obj.consolidated and obj.write_count==n and abs(obj.weight_mass-161*n)<1e-8,'count/gain')
    check((d['field_bytes'],d['control_bytes'],d['retained_array_bytes'])==(266256,48,BUDGET),'bytes')
    check(not hasattr(obj,'__dict__') and all(d[k]==0 for k in
               ['payloads','lineage_nodes','lineage_edges','records','patterns']),'hidden state')
    return d['instance_owned_bytes']

def score(scores,v):
    check(np.isfinite(scores).all(),'numeric error')
    pred,truth = scores>=0,v>=0
    ok = pred==truth
    exact = ok.all(1)
    return (np.array([exact.sum(),ok.sum(),(pred==np.roll(truth,1,axis=0)).sum()]),
            np.packbits(exact),np.packbits(pred,axis=1).tobytes())

def run_path(seed,is_field):
    k,v,noisy,clean = bank(seed)
    enc = phase if is_field else real_phase
    queries = [enc(noisy),enc(clean)]
    obj = RevisedField() if is_field else PackedReal()
    nmod = 2 if is_field else 1
    counts = np.zeros((nmod,2,225,3),dtype=np.int32)
    decisions = np.zeros((nmod,2,225,32),dtype=np.uint8)
    digests = [hashlib.sha256() for _ in range(nmod)]
    diag = {}
    for i in range(256):
        n = i+1
        obj.write(k[i],v[i])
        if is_field:
            owned = audit(obj,n)
            if n==119:
                snapshot = obj.to_bytes()
                check(len(snapshot)==BUDGET,'checkpoint size')
                del obj
                obj = RevisedField.from_bytes(snapshot)
                check(obj.to_bytes()==snapshot,'restore')
                del snapshot
        else:
            check(obj.nbytes()==250656 and obj.n[0]==n,'packed storage')
        if n<32:
            continue
        if is_field:
            coeff = obj.fit()
            old = obj.original_fit()
            if n==171:
                diag['B_over_A'] = float(np.linalg.norm(coeff[1])/np.linalg.norm(coeff[0]))
                diag['instance_bytes'] = owned
                diag['snapshot_bytes'] = len(obj.to_bytes())
                diag['field_budget'] = obj._field.nbytes+obj._control.nbytes
        else:
            W = obj.fit()
            if n==171:
                diag['packed_budget'] = obj.nbytes()
        for j,q in enumerate(queries):
            out = (apply(coeff,q[:n]),unpack(q[:n]@old.T)) if is_field else (q[:n]@W.T,)
            for m,y in enumerate(out):
                a,h,b = score(y,v[:n])
                counts[m,j,n-32,:] = a
                decisions[m,j,n-32,:len(h)] = h
                digests[m].update(b)
            del out,y
        if is_field:
            del coeff,old
            audit(obj,n)
        else:
            del W
    return counts,decisions,[h.hexdigest() for h in digests],diag

def run_one(seed):
    # The first bank object and all its working arrays leave scope before the second run.
    c1,d1,h1,r1 = run_path(seed,True)
    c2,d2,h2,r2 = run_path(seed,False)
    counts = np.stack((c1[0],c2[0],c1[1]))
    decisions = np.stack((d1[0],d2[0],d1[1]))
    return counts,decisions,[h1[0],h2[0],h1[1]],dict(r1,**r2)

if __name__=='__main__':
    E.mkdir(exist_ok=True)
    lock = dict(splits=SPLITS,models=MODELS,cues=CUES,rho=RHO,old_rho=OLD_RHO,
                source=PINS,python=platform.python_version(),numpy=np.__version__,
                hashes={n:sha(HERE/n) for n in ['PLAN.md','field.py','benchmark.py']})
    dump(E/'lock.json',lock)
    for name,first,N,_ in SPLITS:
        results = []
        t = time.perf_counter()
        with ProcessPoolExecutor(max_workers=int(os.environ.get('JOBS','7'))) as pool:
            for i,r in enumerate(pool.map(run_one,range(first,first+N))):
                results.append(r)
                if (i+1)%32==0:
                    print(name,i+1,'of',N,round(time.perf_counter()-t,2),'seconds',flush=True)
        c,d,h,info = zip(*results)
        extras = {k:np.array([r[k] for r in info]) for k in info[0]}
        np.savez_compressed(E/(name+'.npz'),seeds=np.arange(first,first+N),counts=np.stack(c),
                            decisions=np.stack(d),sign_sha256=np.array(h),**extras)
        check(all(sha(HERE/n)==v for n,v in lock['hashes'].items()),'changed design')
        print(name,'prediction hash disagreements',int(np.sum(np.array(h)[:,0]!=np.array(h)[:,1])),flush=True)
