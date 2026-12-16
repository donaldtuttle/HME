"""Noisy, undamaged 64-sign recall. Compare previous benchmark cohorts separately."""
from common import d, np, MUS, inc, save, bootstrap, os
from concurrent.futures import ProcessPoolExecutor

def intact(job):
    seed,lo,hi,check=job
    k,v,q,_=d.bank(seed)
    x0=d.real_phase(k[:hi])
    xq0=d.real_phase(q[:hi])
    counts=np.empty((hi-lo+1,3),int)
    raw_words=[]
    checks=[]
    for a,(name,mu) in enumerate(MUS.items()):
        x=x0.copy()
        xq=xq0.copy()
        x[:,:97]-=mu
        xq[:,:97]-=mu
        if check:
            f=np.zeros((129,129),complex)
            for i,z in enumerate(d.phase(k[:172])-mu):
                f+=inc(z,v[i])
                n=i+1
                if n in (170,171,172):
                    g,c=d.read(f,'direct',0)
                    X=x[:n]
                    err=max(np.max(abs(g-X.T@X)),np.max(abs(c-v[:n].T@X)))
                    assert err<1e-9
                    yp=dict(d.decode(g,c,n,xq[:n]))['ridge']
                    pred=xq[:n]@np.linalg.solve(X.T@X+np.eye(194)*d.RHO*n/2,X.T@v[:n])
                    checks.append((seed,name,n,err,np.max(abs(pred-yp))))
                    assert checks[-1][-1]<1e-8 and np.array_equal(yp>=0,pred>=0)
        for idx,n in enumerate(range(lo,hi+1)):
            X=x[:n]
            g=X.T@X
            g.flat[::195]+=d.RHO*n/2
            y=xq[:n]@np.linalg.solve(g,X.T@v[:n])
            ok=np.all((y>=0)==(v[:n]>0),axis=1)
            counts[idx,a]=int(ok.sum())
            if a==0:
                raw_words.append(np.pad(np.packbits(ok),(0,32-(n+7)//8)))
    return counts,np.asarray(raw_words),checks

def report(label,lo,hi,boot,pool):
    path=d.ST/'evidence'/(label+'.npz')
    with np.load(path) as archive:
        seeds=archive['seeds']
        ref=archive['decisions'][:,0]
        if label=='fresh':
            ref=ref[:,0]
    assert len(seeds)==(256 if label=='fresh' else 2048)
    jobs=[(int(seed),lo,hi,j<3) for j,seed in enumerate(seeds)]
    results=list(pool.map(intact,jobs,chunksize=2))
    counts,words,checks=zip(*results)
    words=np.stack(words)
    assert np.array_equal(ref,words[:,:,:ref.shape[-1]]),ref.shape
    print(label,len(seeds),'banks, raw word parity',len(seeds)*sum(range(lo,hi+1)),flush=True)
    counts=np.stack(counts)
    loads=np.arange(lo,hi+1)
    sums=counts.sum(axis=0)
    total=len(seeds)*loads
    save(label+'_banks.csv','seed load raw gaussian sphere',
         ((s,n,*row) for s,c in zip(seeds,counts) for n,row in zip(loads,c)))
    save(label+'_checks.csv','seed mode load max_stat_error max_score_error',
         (row for group in checks for row in group))
    save(label+'_curve.csv','load total raw_hits gaussian_hits sphere_hits raw_rate gaussian_rate sphere_rate',
         ((n,m,*c,*(c/m)) for n,m,c in zip(loads,total,sums)))
    if label=='fresh':
        for a,name in enumerate(MUS):
            passed=10*sums[:,a]>=9*total
            fail=np.where(~passed)[0][0]
            print(name,'capacity',loads[fail]-1,'later passes',loads[fail:][passed[fail:]],flush=True)
    rows=[]
    for n in (170,171,172):
        z=counts[:,n-lo,:]/n
        metric=np.column_stack((z,z[:,1:]-z[:,[0]]))
        ci=bootstrap(np.random.default_rng(boot),metric)
        for col,method in enumerate([*MUS,'gaussian-raw','sphere-raw']):
            row=[n,method,int(round(metric[:,col].sum()*n)),n*len(seeds),metric[:,col].mean(),*ci[:,col]]
            rows.append(row)
            print(*row,flush=True)
    save(label+'_threshold.csv','load method hits_or_difference words rate_or_difference lo hi',rows)

if __name__=='__main__':
    print(MUS,flush=True)
    with ProcessPoolExecutor(max_workers=int(os.getenv('JOBS','6'))) as pool:
        report('boundary',170,172,91823024,pool)
        report('fresh',32,256,91823023,pool)
