"""Post hoc bank bootstrap and simulated count errors that bypass validation."""
from verify import HERE, LOADS, d, MUS, np, os, save, hits, ProcessPoolExecutor
from common import bootstrap
import csv

def intervals():
    with (HERE/'independent.csv').open() as stream:
        vals=np.array([[int(r[k]) for k in ('seed','load','raw','centered','affine')] for r in csv.DictReader(stream)])
    vals=vals.reshape(2048,3,5)
    assert np.array_equal(vals[:,:,0],np.tile(np.arange(142530000,142532048)[:,None],(1,3)))
    assert np.array_equal(vals[:,:,1],np.tile(LOADS,(2048,1)))
    result=[]
    for i,n in enumerate(LOADS):
        x=vals[:,i,2:]*(100./n)
        obs=np.c_[x,x[:,2]-x[:,0],x[:,2]-x[:,1]]
        ci=bootstrap(np.random.default_rng(303),obs)
        for j,label in enumerate(['raw','centered','affine','affine-raw','affine-centered']):
            result.append((n,label,obs[:,j].mean(),ci[0,j],ci[1,j]))
            print(*result[-1],flush=True)
    save('intervals.csv','load condition percent_or_points low95 high95',result)

N=171
CHANGED=(N,*(N^(1<<bit) for bit in [0,1,3,7,8]))
def fault(seed):
    k,v,q,_=d.bank(seed)
    X=d.real_phase(k[:N])
    Q=d.real_phase(q[:N])
    m=np.r_[np.full(97,MUS['sphere']),np.zeros(97)]
    unit=np.outer(m,m)
    stored=X.T@X-N*unit
    xy=X.T@v[:N]
    out=[]
    for new_count in CHANGED:
        for treatment in ('restore','ridge','both'):
            add=new_count if treatment!='ridge' else N
            reg=new_count if treatment!='restore' else N
            gram=stored+add*unit
            gram.flat[::195]+=0.01*reg/2
            pred=Q@np.linalg.solve(gram,xy)
            out.append(hits(pred,v[:N]))
    return out

def simulate():
    seeds=range(142530000,142532048)
    with ProcessPoolExecutor(max_workers=int(os.environ.get('JOBS','5'))) as pool:
        a=np.array(list(pool.map(fault,seeds,chunksize=8))).reshape(len(seeds),len(CHANGED),3)
    with (HERE/'independent.csv').open() as stream:
        ref=np.array([int(r['raw']) for r in csv.DictReader(stream) if int(r['load'])==N])
    assert np.all(a[:,0,:]==ref[:,None])
    save('count_faults.csv','seed count restore_hits ridge_hits combined_hits',
         ((seed,c,*row) for seed,bank in zip(seeds,a) for c,row in zip(CHANGED,bank)))
    rates=100*a.mean(axis=0)/N
    save('count_effect.csv','count restore_pct ridge_pct combined_pct',((c,*row) for c,row in zip(CHANGED,rates)))
    print('Count, restoration only, penalty only, both')
    for c,row in zip(CHANGED,rates):
        print(c,*row)
if __name__=='__main__':
    intervals()
    simulate()
