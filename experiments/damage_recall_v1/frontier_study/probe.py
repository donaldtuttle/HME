"""Reconstruction of the pasted packed-real probe, with per-bank records."""
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'center_check'))
from common import d,np,MUS
from concurrent.futures import ProcessPoolExecutor
from time import perf_counter
import csv
MU = MUS["sphere"]
RHO = 0.01
LOADS = (64, 96, 128, 150, 172)
LOSS = (0, 1, 5)
TAUS = (0.0, 0.003, 0.01, 0.03, 0.1)
TRI = np.triu_indices(194)
NS = len(TRI[0])
def trial(j):
    k,v,q,_ = d.bank(7500000+j)
    X=d.real_phase(k).copy()
    X[:,:97]-=MU
    Q=d.real_phase(q).copy()
    Q[:,:97]-=MU
    out=np.zeros((len(LOADS),len(LOSS),len(TAUS)+1),int)
    for a,n in enumerate(LOADS):
        x,y=X[:n],v[:n]
        raw=np.concatenate(((x.T@x)[TRI],(y.T@x).ravel(),x.sum(0),y.sum(0),[0.]))
        raw=raw[:len(raw)//2*2].view(complex) if len(raw)%2==0 else np.r_[raw,0.].view(complex)
        assert raw.nbytes+8==252728
        order=np.random.default_rng([7600000,j,n]).permutation(raw.size)
        for b,pct in enumerate(LOSS):
            data=raw.copy()
            data[order[:int(np.rint(raw.size*pct/100))]]=0
            f=data.view(float)
            g=np.empty((194,194))
            g[TRI]=f[:NS]
            g.T[TRI]=f[:NS]
            c=f[NS:NS+64*194].reshape(64,194)
            s=f[NS+64*194:NS+64*194+194]
            t=f[NS+64*194+194:NS+64*194+258]
            gc=g-np.outer(s,s)/n
            cc=c-np.outer(t,s)/n
            w,V=np.linalg.eigh(gc)
            L=cc@V
            Rq=V.T@(Q[:n]-s/n).T
            def score(m):
                return int(((((L*m)@Rq).T+t/n>=0)==(y>0)).all(1).sum())
            out[a,b,0]=score(1/(w+RHO*n/2))
            for i,tau in enumerate(TAUS):
                out[a,b,i+1]=score(np.where(w>=tau*n,1/(np.maximum(w,0)+RHO*n/2),0.))
    return out
if __name__=="__main__":
    start=perf_counter()
    B=96
    with ProcessPoolExecutor(max_workers=5) as p:
        results=np.array(list(p.map(trial,range(B))))
    r=results.sum(0)
    np.save(HERE/'probe_counts.npy',results)
    seen=[]
    with (HERE/'probe.csv').open('w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['load','loss','ridge']+[str(t) for t in TAUS])
        for a,n in enumerate(LOADS):
            for b,pct in enumerate(LOSS):
                rates=100*r[a,b]/(B*n)
                print(n,pct,*(f'{x:.2f}' for x in rates))
                writer.writerow([n,pct,*rates])
                seen.append(round(rates[3],2))
    assert seen==[100,96.70,47.31,100,92.26,15.21,99.94,72.4,1.77,95.1,39.99,.26,68.37,13.91,.07]
    print('Elapsed',perf_counter()-start)
