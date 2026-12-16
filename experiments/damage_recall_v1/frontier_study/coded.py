"""Exact packed-state protection on a whole-cell zero-erasure channel.

The decoder sees the snapshot only. The corruption harness does not transmit
the erasure indices. All scratch space is separate from the 266304 byte state.
"""
from sweep import np,os,HERE,time,ProcessPoolExecutor,pack,data,original_mask,DEV,MASK,BANKS,solve,equations
import csv,struct,sys
import erasure as ec
N=172
HEAD=struct.Struct('<8sQQQQQ')
ID=b'HMEEC001'
ALL=(1<<64)-1

def wrap(payload,n):
    code=ec.encode(payload)
    # Pick a low 64-bit value that occurs in no cell. At most N values
    # are occupied, so one of 1..N+1 is available even on arbitrary data.
    lanes=code.view('<u8').reshape(ec.N,2)
    lo=lanes[:,0]
    used=np.zeros(ec.N+2,bool)
    used[0]=True
    used[lo[lo<=ec.N+1].astype(np.intp)]=True
    key=int(np.flatnonzero(~used)[0])
    lanes[:,0]^=np.uint64(key)
    assert not np.any(lanes[:,0]==0)
    head=HEAD.pack(ID,n,n^ALL,key,key^ALL,ec.N)
    assert len(head)==48 and code.nbytes+len(head)==266304
    return head,code

def unwrap(head,code):
    tag,n,nbar,key,keybar,size=HEAD.unpack(head)
    if (tag!=ID or (n^nbar)!=ALL or n==0 or (key^keybar)!=ALL or size!=ec.N or
            not 1<=key<=ec.N+1 or code.nbytes!=ec.N*16):
        raise ValueError('bad control')
    buf=code.copy()
    lanes=buf.view('<u8').reshape(ec.N,2)
    missing=np.flatnonzero((lanes[:,0]==0)&(lanes[:,1]==0))
    lanes[:,0]^=np.uint64(key)
    return ec.recover(buf,missing),n,missing

def multitrial(args):
    base,mask,j=args
    X,v,Q,*_=data(base+j)
    src=pack(X[:N],v[:N])
    head,code=wrap(src,N)
    order=original_mask(mask,j,N,ec.N)
    sizes=[0,166,832]
    if j<8:
        sizes.extend([846,847])
    ref=None
    rows=[]
    for cut in sizes:
        damaged=code.copy()
        damaged.view('u1').reshape(-1,16)[order[:cut]]=0
        try:
            recovered,n,detected=unwrap(head,damaged)
        except ValueError as exc:
            if cut!=847 or '846' not in str(exc): raise
            rows.append((base+j,cut,'rejected','','',''))
            continue
        assert cut<=846 and np.array_equal(detected,np.sort(order[:cut]))
        assert src.tobytes()==recovered.tobytes() and n==N
        correct=solve(equations(recovered,'packed',n,Q[:n]),v[:n])[0]
        if ref is None:
            ref=correct
        assert np.array_equal(ref,correct)
        rows.append((base+j,cut,'identical',int(correct[0]),int(correct[1]),int(np.count_nonzero(detected>=ec.K))))
    return rows

if __name__=='__main__':
    groups=[('validation',DEV,MASK,BANKS),('probe',7500000,7600000,96),('previous',142530000,7770000,2048)]
    start=time.perf_counter()
    with ProcessPoolExecutor(max_workers=int(os.getenv('JOBS','3'))) as executor:
        for group,base,mask,banks in groups:
            with (HERE/('coded_'+group+'.csv')).open('w',newline='') as fp:
                writer=csv.writer(fp,lineterminator='\n')
                writer.writerow('seed erased status word_hits bit_hits parity_erased'.split())
                totals=np.zeros(3,int)
                jobs=((base,mask,j) for j in range(banks))
                for i,rows in enumerate(executor.map(multitrial,jobs,chunksize=2)):
                    writer.writerows(rows)
                    totals+=[r[3] for r in rows[:3]]
                    if (i+1)%128==0:
                        fp.flush()
                        print(group,i+1,time.perf_counter()-start,flush=True)
                print(group,'hits',totals,'rates',totals/(N*banks),flush=True)
                if group=='previous':
                    assert np.all(totals==317684)
