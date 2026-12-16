"""How stable are the maxima? Exploratory paired bank bootstrap."""
from sweep import np,HERE,LAYOUTS,LOSS
from frontier_analysis import save
def main():
    with np.load(HERE/'sweep.npz') as f:
        y=f['counts'][...,0].astype(float)
        n=f['loads']
    B=len(y)
    rng=np.random.default_rng(7790000)
    results=[]
    for _ in range(100):
        ids=rng.integers(B,size=(100,B))
        w=np.array([np.bincount(row,minlength=B) for row in ids],float)
        totals=(w@y.reshape(B,-1)).reshape(len(w),*y.shape[1:])
        ok=10*totals>=9*B*n[None,:,None,None,None]
        # Require the same decoder at this and all smaller losses.
        eligible=np.logical_and.accumulate(ok,axis=3).any(axis=-1)
        assert eligible.any(axis=1).all()
        results.append((eligible*n[None,:,None,None]).max(axis=1))
    out=np.concatenate(results)
    out=np.concatenate((out,out[:,1:]-out[:,:1]),axis=1)
    levels=np.percentile(out,[2.5,50,97.5],axis=0,method='nearest')
    rows=[]
    for j,arm in enumerate((*LAYOUTS,'field-minus-packed')):
        for k,loss in enumerate(LOSS):
            rows.append([arm,loss,*levels[:,j,k]])
            print(*rows[-1])
    save('frontier_sensitivity.csv','arm loss low median high',rows)
if __name__=='__main__':
    main()
