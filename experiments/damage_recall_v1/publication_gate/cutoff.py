"""Check only the archived zero-threshold row and a small positive tolerance.
No fresh banks, no editing the original evidence. Launch from any directory.
"""
from pathlib import Path
import sys, csv, time, os
HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'frontier_study'
sys.path.insert(0,str(BASE))
from sweep import np, data, pack, field, equations, original_mask, RHO, ProcessPoolExecutor, FULL, LOSS, LAYOUTS, MASK, DEV, BANKS
EPS=1e-9

def check(j):
    X,v,Q,Z,Y=data(DEV+j)
    out=np.zeros((len(FULL),2,len(LOSS),2,2),dtype=np.int32)
    near=np.zeros(out.shape[:3],dtype=np.int16)
    for a,n in enumerate(FULL):
        for i,layout in enumerate(LAYOUTS):
            raw=pack(X[:n],v[:n]) if i==0 else field(Z[:n],Y[:n])
            order=original_mask(MASK,j,n,raw.size)
            for b,pct in enumerate(LOSS):
                state=raw.copy()
                state.flat[order[:round(state.size*pct/100)]]=0
                G,C,xq,offset=equations(state,layout,n,Q[:n])
                w,V=np.linalg.eigh(G)
                L,R=C@V,V.T@xq.T
                inv=1/(w+RHO*n/2)
                near[a,i,b]=np.count_nonzero((w>=0)&(w<EPS*n))
                for k,t in enumerate((0.,EPS)):
                    if k==1 and not near[a,i,b]:
                        out[a,i,b,1]=out[a,i,b,0]
                        continue
                    pred=((L*np.where(w>=t*n,inv,0.))@R).T+offset
                    assert np.isfinite(pred).all()
                    ok=(pred>=0)==(v[:n]>0)
                    out[a,i,b,k]=[ok.all(1).sum(),ok.sum()]
    return out,near

def report():
    with np.load(BASE/'sweep.npz') as f:
        assert np.array_equal(f['seeds'],np.arange(DEV,DEV+BANKS))
        assert tuple(f['loads'])==FULL and f['methods'][1]=='tau0'
        old=f['counts'][:,:,:,:,1,:]
    with np.load(HERE/'cutoff.npz') as f:
        new,near=f['counts'],f['near']
    print('Local zero cutoff versus archived mismatched bank-load-layout-loss rows:',np.sum(np.any(new[...,0,:]!=old,axis=-1)))
    print('Bank-load-layout-loss rows changed under tolerance (words, bits):',np.sum(new[...,1,:]!=new[...,0,:],axis=(0,1,2,3)))
    with (HERE/'cutoff_summary.csv').open('w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow('layout load loss words old_hits tol_hits banks_with_newly_excluded_modes banks_changed_hits'.split())
        for i,model in enumerate(LAYOUTS):
            for b,pct in enumerate(LOSS):
                hits=new[:,:,i,b,:,0].sum(axis=0)
                denom=BANKS*np.array(FULL)
                ok=hits*10>=9*denom[:,None]
                print(model,pct,'max loads',*[max(np.array(FULL)[col],default=None) for col in ok.T])
                for a,n in enumerate(FULL):
                    v=new[:,a,i,b,:,0]
                    writer.writerow([model,n,pct,denom[a],*hits[a],(near[:,a,i,b]>0).sum(),(v[:,0]!=v[:,1]).sum()])
                    if n==172 or (n==64 and pct==1 and i==0):
                        print('load',n,'old/tolerance percent',100*hits[a]/denom[a])
if __name__=='__main__':
    if '--report' not in sys.argv:
        start=time.perf_counter()
        chunks=[]
        with ProcessPoolExecutor(max_workers=int(os.getenv('JOBS','7'))) as pool:
            for j,result in enumerate(pool.map(check,range(BANKS))):
                chunks.append(result)
                if j%16==15: print(j+1,'banks',round(time.perf_counter()-start,2),flush=True)
        counts,near=zip(*chunks)
        np.savez_compressed(HERE/'cutoff.npz',counts=np.stack(counts),near=np.stack(near),epsilon=EPS)
    report()
