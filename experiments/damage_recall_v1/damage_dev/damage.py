"""Offline development fixtures, independent of formal evaluation."""
import os
for e in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS","VECLIB_MAXIMUM_THREADS"):
    os.environ[e]="1"
from pathlib import Path
import sys, csv, hashlib, json
from concurrent.futures import ProcessPoolExecutor
import numpy as np
HERE=Path(__file__).resolve().parent
ST=Path(os.getenv('WL1_DIR',HERE.parent/'work/experiments/revised_write_v1')).resolve()
os.environ.setdefault("HME_SOURCE",str(HERE.parent/"source"))
sys.path.insert(0,str(ST))
from benchmark import bank, PackedReal, real_phase
from field import RevisedField, phase, RHO, slots
N=129
LOSS=(0,1,5,*range(10,101,10))
ORDER=('wl1','direct','fft','orthogonal','packed')
R,C=slots()
II,JJ=np.tril_indices(97)
REV=(-np.arange(N))%N

def qr(seed):
    rng=np.random.default_rng(seed)
    def factor():
        q,r=np.linalg.qr(rng.normal(size=(N,N)))
        return q*np.sign(r.diagonal())
    return factor(),factor()

def increment(k,v):
    z=phase(k)
    y=v[:32]+1j*v[32:]
    u=np.r_[z,y]
    f=np.outer(u,u.conj())
    t=np.r_[np.outer(z,z)[II,JJ],np.outer(y,z).ravel()]
    f[R,C]+=1j*t
    f[C,R]+=1j*t.conj()
    f[0,0]+=1j
    return f[:,REV].copy()

def read(a,arm,seed):
    if arm=='packed':
        x=a.view(np.float64)
        g=np.empty((194,194))
        i,j=np.triu_indices(194)
        g[i,j]=g[j,i]=x[:len(i)]
        return g,x[len(i):-1].reshape(64,194)
    if arm=='fft':
        a=np.fft.ifft2(a,norm='ortho')
    if arm=='orthogonal':
        l,r=qr(seed)
        a=l.T@a@r
    f=a[:,REV]
    h=(f+f.conj().T)/2
    s=(f-f.conj().T)/(2j)
    p=np.empty((97,97),complex)
    p[II,JJ]=p[JJ,II]=s[R[:4753],C[:4753]]
    d=s[R[4753:],C[4753:]].reshape(32,97)
    g,c=h[:97,:97],h[97:,:97]
    gram=.5*np.block([[(g+p).real,(p-g).imag],[(p+g).imag,(g-p).real]])
    cross=.5*np.block([[(c+d).real,(d-c).imag],[(c+d).imag,(c-d).real]])
    return gram,cross

def decode(g,c,n,x):
    w,V=np.linalg.eigh(g)
    left=c@V
    right=V.T@x.T
    inv=1/(w+RHO*n/2)
    for policy,m in [('ridge',inv),('truncated',np.where(w>=.1*n,inv,0.))]:
        pred=((left*m)@right).T
        if not np.isfinite(pred).all():
            raise ValueError('nonfinite')
        yield policy,pred

def run(idx):
    seed=4800000+idx
    keys,v,queries,_=bank(seed)
    yseed=900+idx
    field,packed=RevisedField(),PackedReal()
    states={k:np.zeros((N,N),complex) for k in ('direct','fft','orthogonal')}
    rows=[]
    info=[]
    for i in range(171):
        field.write(keys[i],v[i])
        packed.write(keys[i],v[i])
        delta=increment(keys[i],v[i])
        states['direct']+=delta
        states['fft']+=np.fft.fft2(delta,norm='ortho')
        l,r=qr(yseed)
        states['orthogonal']+=l@delta@r.T
        del l,r,delta
        n=i+1
        if n not in (64,171):continue
        x=real_phase(queries[:n])
        ref=x@packed.fit().T
        snap=dict(states,wl1=field.patch_copy(),packed=np.concatenate([packed.sym,packed.cross.ravel(),[0.]]).view(np.complex128))
        err=float(abs(snap['direct']-snap['wl1']).max())
        if err>1e-9:raise AssertionError(err)
        for arm in ORDER:
            raw=snap[arm]
            count=raw.size
            assert raw.nbytes+(8 if arm=='packed' else 48)<=266304
            power=np.abs(raw.ravel())**2
            rng=np.random.default_rng([5500000,idx,n,count])
            rand=rng.permutation(count)
            strip=(rng.integers(count)+np.arange(count))%count
            goal=np.argsort(-power,kind='stable')
            for damage,order in [('random',rand),('contiguous',strip),('targeted',goal)]:
                for loss in LOSS:
                    cut=int(np.rint(count*loss/100))
                    ix=order[:cut]
                    a=raw.copy(order='C')
                    a.flat[ix]=0
                    frac=power[ix].sum()/power.sum()
                    g,c=read(a,arm,yseed)
                    for policy,pred in decode(g,c,n,x):
                        if loss==0 and policy=='ridge':
                            delta0=float(np.max(np.abs(pred-ref)))
                            if delta0>1e-8: raise AssertionError((arm,delta0))
                            if damage=='random':info.append((n,arm,err,delta0))
                        ok=(pred>=0)==(v[:n]>0)
                        rows.append((idx,n,arm,damage,loss,policy,int(ok.all(1).sum()),int(ok.sum()),
                                     float(np.sqrt(((pred-v[:n])**2).mean())),float(frac)))
        del snap
    return rows,info

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
if __name__=='__main__':
    hashes={p.name:digest(p) for p in [HERE/'PLAN.md',HERE/'damage.py',ST/'field.py',ST/'benchmark.py']}
    (HERE/'lock.json').write_text(json.dumps(hashes,indent=2)+'\n')
    with (HERE/'trials.csv').open('w',newline='') as f, (HERE/'checks.csv').open('w',newline='') as j:
        out=csv.writer(f,lineterminator='\n')
        out.writerow('bank n arm damage loss decoder whole bits rmse energy_lost'.split())
        audit=csv.writer(j,lineterminator='\n')
        audit.writerow('bank n arm direct_patch_max_error clean_path_max_score_error'.split())
        with ProcessPoolExecutor(max_workers=6) as pool:
            for idx,(rows,diag) in enumerate(pool.map(run,range(24))):
                out.writerows(rows)
                audit.writerows((idx,*row) for row in diag)
                print(idx+1,len(rows),flush=True)
