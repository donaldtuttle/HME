"""Integer load sweep of two centered affine layouts, with the pasted probe as an independent reference."""
from probe import np,d,TRI,NS,MU,TAUS,LOSS,LOADS,HERE,RHO,ProcessPoolExecutor
import time,os,hashlib

METHODS=('ridge','tau0','tau.003','tau.01','tau.03','tau.1')
LAYOUTS=('packed','field')
ROW,COL=np.tril_indices(129,-1)
P=97*98//2
D=P+32*97
STOP=D+129
assert D==7857 and len(ROW)-D==399 and STOP<=len(ROW)
A,B=ROW[:STOP],COL[:STOP]
FULL=tuple(range(32,193))
DEV=7750000
MASK=7760000
BANKS=128

def data(seed):
    k,v,q,_=d.bank(seed)
    X=d.real_phase(k)
    X[:,:97]-=MU
    Q=d.real_phase(q)
    Q[:,:97]-=MU
    Z=d.phase(k)-MU
    Y=v[:,:32]+1j*v[:,32:]
    assert np.max(abs(Z-(X[:,:97]+1j*X[:,97:])))<1e-12
    return X,v,Q,Z,Y

def pack(x,y):
    return np.concatenate(((x.T@x)[TRI],(y.T@x).ravel(),x.sum(0),y.sum(0),[0.])).view(np.complex128)

def field(z,y):
    u=np.column_stack((z,y))
    f=u.T@u.conj()
    t=np.concatenate(((z.T@z)[d.II,d.JJ],(y.T@z).ravel(),u.sum(0)))
    f[A,B]+=1j*t
    f[B,A]+=1j*t.conj()
    f[0,0]+=1j*len(z)
    return f[:,d.REV].copy(order='C')

def unpack(raw,model):
    if model=='packed':
        f=raw.view(float)
        g=np.empty((194,194))
        g[TRI]=g.T[TRI]=f[:NS]
        u=NS+64*194
        return g,f[NS:u].reshape(64,194),f[u:u+194],f[u+194:u+258]
    g,c=d.read(raw,'direct',0)
    a,b=A[D:],B[D:]
    sums=(raw[a,(-b)%129]-raw[b,(-a)%129].conj())/(2j)
    return g,c,np.r_[sums[:97].real,sums[:97].imag],np.r_[sums[97:].real,sums[97:].imag]

def equations(raw,model,n,q):
    g,c,s,t=unpack(raw,model)
    return g-np.outer(s,s)/n,c-np.outer(t,s)/n,q-s/n,t/n

def solve(eq,v):
    g,c,query,offset=eq
    n=len(v)
    w,V=np.linalg.eigh(g)
    L=c@V
    R=V.T@query.T
    def count(m):
        pred=((L*m)@R).T+offset
        if not np.isfinite(pred).all():
            raise ValueError('nonfinite')
        signs=pred>=0
        return np.count_nonzero((signs==(v>0)).all(axis=1)),np.count_nonzero(signs==(v>0))
    inv=1/(w+RHO*n/2)
    return np.array([count(inv)]+[count(np.where(w>=tau*n,inv,0.)) for tau in TAUS],dtype='int32')

def original_mask(mask_seed,j,n,total):
    return np.random.default_rng([mask_seed,j,n]).permutation(total)

def run(job):
    j,rep=job
    seeds=(7500000,7600000) if rep else (DEV,MASK)
    X,v,Q,Z,Y=data(seeds[0]+j)
    loads=LOADS if rep else FULL
    counts=np.zeros((len(loads),2,3,6,2),dtype='int32')
    err=0.
    for i,n in enumerate(loads):
        for b,model in enumerate(LAYOUTS):
            raw=pack(X[:n],v[:n]) if b==0 else field(Z[:n],Y[:n])
            assert raw.nbytes+(8 if b==0 else 48)==(252728 if b==0 else 266304)
            order=original_mask(seeds[1],j,n,raw.size)
            for p,loss in enumerate(LOSS):
                state=raw.copy()
                state.flat[order[:round(raw.size*loss/100)]]=0
                current=equations(state,model,n,Q[:n])
                if p==0:
                    if b==0:
                        ref=current
                    else:
                        err=max(err,max(float(np.max(abs(x-y))) for x,y in zip(ref,current)))
                        if err>1e-9: raise AssertionError(err)
                        # Intact matrices agree. Score both separately at all supplied loads,
                        # at the three boundary loads, and on the first two complete banks.
                        if not (rep or n in (170,171,172) or j<2):
                            counts[i,1,0]=counts[i,0,0]
                            continue
                counts[i,b,p]=solve(current,v[:n])
        if not np.array_equal(counts[i,0,0],counts[i,1,0]):
            raise ValueError(('intact count disagreement',j,n,counts[i,:,0]))
    return counts,err

def main():
    start=time.perf_counter()
    for rep,size,file in [(True,96,'replay'),(False,BANKS,'sweep')]:
        with ProcessPoolExecutor(max_workers=int(os.getenv('JOBS','6'))) as p:
            vals=[]
            for r in p.map(run,[(j,rep) for j in range(size)]):
                vals.append(r)
                if len(vals)%8==0:
                    print(file,len(vals),round(time.perf_counter()-start,1),flush=True)
        counts,err=zip(*vals)
        counts=np.stack(counts)
        if rep:
            assert np.array_equal(counts[:,:,0,:,:,0],np.load(HERE/'probe_counts.npy'))
        np.savez_compressed(HERE/(file+'.npz'),counts=counts,max_intact_err=err,
                            methods=METHODS,layouts=LAYOUTS,loss=LOSS,loads=LOADS if rep else FULL,
                            seeds=np.arange(size)+(7500000 if rep else DEV))
        print('maximum intact statistic discrepancy',max(err),flush=True)
if __name__=='__main__':
    main()
