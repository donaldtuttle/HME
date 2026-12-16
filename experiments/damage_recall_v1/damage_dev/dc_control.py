"""Post-hoc diagnostic. Reuse the same 128 follow-up banks, no new performance claim."""
from damage import HERE, N, np, bank, read, decode, increment, qr, real_phase, ProcessPoolExecutor, csv

def dc_factors(seed):
    # A Householder reflection rotates Q's first row to the constant unit vector.
    def align(Q):
        b=Q[0]-1/np.sqrt(N)
        return Q-2*np.outer(Q@b,b)/(b@b)
    return tuple(align(a) for a in qr(seed))

def trial(j):
    seed=5200+j
    k,v,query,_=bank(6100000+j)
    n=64
    x=real_phase(query[:n])
    states={m:np.zeros((N,N),complex) for m in ('fft','dc_aligned')}
    for i in range(n):
        d=increment(k[i],v[i])
        states['fft']+=np.fft.fft2(d,norm='ortho')
        l,r=dc_factors(seed)
        states['dc_aligned']+=l@d@r.T
    if abs(states['fft'][0,0]-states['dc_aligned'][0,0])>1e-8:raise ValueError('DC')
    del l,r,d
    order=np.random.default_rng([6200000,j,N*N]).permutation(N*N)
    rest=order[order!=0]
    rows=[]
    for method,raw in states.items():
        for percent in (5,10):
            m=round(raw.size*percent/100)
            for variant,ix in [('random',order[:m]),('keep_DC',rest[:m]),('remove_DC',np.r_[0,rest[:m-1]])]:
                data=raw.copy()
                data.flat[ix]=0
                if method=='fft':
                    restored=np.fft.ifft2(data,norm='ortho')
                else:
                    l,r=dc_factors(seed)
                    restored=l.T@data@r
                    del l,r
                g,c=read(restored,'direct',seed)
                for name,score in decode(g,c,n,x):
                    if name!='truncated': continue
                    hits=((score>=0)==(v[:n]>=0)).all(1).sum()
                    rows.append((j,method,percent,variant,hits))
    return rows

if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=6) as pool, (HERE/'dc.csv').open('w',newline='') as stream:
        writer=csv.writer(stream,lineterminator='\n')
        writer.writerow(['bank','arm','loss','mask','whole'])
        for row in pool.map(trial,range(128)):
            writer.writerows(row)
