"""Replay the proposed centering diagnostic with the original pilot's loaders and solvers."""
from common import d, np, MUS, inc, save, bootstrap, os, PILOT, csv
from concurrent.futures import ProcessPoolExecutor
from collections import defaultdict
N=64
BANKS=128
TRI=np.triu_indices(194)
ARMS=('direct','fft','packed')
MODES=(*MUS,'residual')

def pack(sym,cross):
    return np.concatenate((sym,cross.ravel(),[0.])).view(complex)

def mean_pattern():
    # Encode only the deterministic mean outer product and exclude the count marker.
    mu=MUS['sphere']
    one=inc(np.full(97,mu,dtype=complex),np.zeros(64))
    one[0,0]-=1j
    center=np.r_[np.full(97,mu),np.zeros(97)]
    gram=np.outer(center,center)
    pat={'direct':one,'fft':np.fft.fft2(one,norm='ortho'),
         'packed':pack(gram[TRI],np.zeros((64,194)))}
    for arm in ARMS:
        g,c=d.read(pat[arm],arm,0)
        assert np.max(abs(g-gram))<1e-12 and np.max(abs(c))<1e-12
    return pat

def trial(j):
    k,v,noisy,_=d.bank(6100000+j)
    v=v[:N]
    zs=d.phase(k[:N])
    mean=np.mean(zs)
    rows=[]
    deltas=mean_pattern()
    for mode in MODES:
        mu=MUS.get(mode,0.)
        residual=mode=='residual'
        states={a:np.zeros((129,129),complex) for a in ('direct','fft')}
        sym=np.zeros(194*195//2)
        cross=np.zeros((64,194))
        for a in range(N):
            z=zs[a]-mu
            dt=inc(z,v[a])
            if residual:
                dt-=deltas['direct']
            states['direct']+=dt
            states['fft']+=np.fft.fft2(dt,norm='ortho')
            x=np.r_[z.real,z.imag]
            sym+=np.outer(x,x)[TRI]
            if residual:
                sym-=deltas['packed'].view(float)[:sym.size]
            cross+=v[a][:,None]*x
        states['packed']=pack(sym,cross)
        xq=d.real_phase(noisy[:N])
        xq[:,:97]-=mu
        X=d.real_phase(k[:N])
        X[:,:97]-=mu
        ref=xq@np.linalg.solve(X.T@X+np.eye(194)*d.RHO*N/2,X.T@v)
        for arm,raw in states.items():
            assert raw.nbytes+(8 if arm=='packed' else 48)<=266304
            order=np.random.default_rng([6200000,j,raw.size]).permutation(raw.size)
            rest=order[order!=0]
            power=abs(raw.ravel())**2
            top=power.max()/power.sum()
            dc=power[0]/power.sum()
            for pct in (0,5,10):
                m=round(raw.size*pct/100)
                masks=[('random',order[:m])]
                if arm=='fft' and pct:
                    masks.extend([('keep_DC',rest[:m]),('remove_DC',np.r_[0,rest[:m-1]])])
                for mask,ix in masks:
                    a=raw.copy()
                    a.flat[ix]=0
                    if residual:
                        a+=N*deltas[arm]
                    g,c=d.read(a,arm,0)
                    if pct==0:
                        assert np.max(abs(g-X.T@X))<1e-9
                        assert np.max(abs(c-v.T@X))<1e-9
                    for pol,pred in d.decode(g,c,N,xq):
                        if pct==0 and pol=='ridge':
                            assert np.max(abs(pred-ref))<1e-8
                        ok=(pred>=0)==(v>0)
                        rows.append((j,mode,arm,pct,mask,pol,int(ok.all(1).sum()),int(ok.sum()),top,dc))
    return rows,mean

def replay(rows):
    raw={(j,arm,loss,mask,pol):(w,b) for j,mode,arm,loss,mask,pol,w,b,*_ in rows if mode=='raw'}
    dc_count=count=0
    with (PILOT/'followup.csv').open() as f:
        for r in csv.DictReader(f):
            arm=r['arm']
            if arm not in (*ARMS,'wl1'):
                continue
            key=(int(r['bank']),'direct' if arm=='wl1' else arm,int(r['loss']),'random',r['decoder'])
            assert raw[key]==(int(r['whole']),int(r['bits']))
            count+=1
    with (PILOT/'dc.csv').open() as f:
        for r in csv.DictReader(f):
            if r['arm']=='fft':
                assert raw[int(r['bank']),'fft',int(r['loss']),r['mask'],'truncated'][0]==int(r['whole'])
                dc_count+=1
    assert (count,dc_count)==(3072,768)
    print('Verified raw word/bit rows and FFT DC word rows:',count,dc_count)

def report(rows):
    obs=defaultdict(list)
    for j,mode,arm,pct,mask,pol,w,b,top,dc in rows:
        seq=obs[mode,arm,pct,mask,pol]
        assert len(seq)==j
        seq.append((w,b,top,dc))
    summary=[]
    for key,values in obs.items():
        assert len(values)==BANKS
        a=np.array(values)
        w,b,top,dc=a.mean(axis=0)
        summary.append((*key,int(w*BANKS),int(b*BANKS),w/N,b/N**2,top,dc))
        if key[-1]=='truncated' and (key[-2]=='random' or key[2]==5):
            print(*key,round(w/N*100,4),round(dc*100,4))
    save('damage_summary.csv','mode arm loss mask decoder words bits word_rate bit_rate top_energy cell0_energy',summary)
    def series(mode,arm,pct,mask='random'):
        return np.array(obs[mode,arm,pct,mask,'truncated'])[:,0]/N
    comparisons=[]
    rng=np.random.default_rng(1)
    for modes in (('raw','gaussian'),('sphere','residual')):
        for p in (5,10):
            for mode in modes:
                diff=series(mode,'fft',p)-series(mode,'packed',p)
                low,high=bootstrap(rng,diff)
                comparisons.append((mode,p,'fft-packed',diff.mean(),low,high))
    for mode in MODES:
        for p in (5,10):
            diff=series(mode,'fft',p,'keep_DC')-series(mode,'fft',p,'remove_DC')
            comparisons.append((mode,p,'fft_keep-remove',diff.mean(),*bootstrap(rng,diff)))
    for r in comparisons:
        print(*r)
    save('contrasts.csv','mode loss contrast rate_difference lo hi',comparisons)

if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=int(os.getenv('JOBS','5'))) as pool:
        groups,means=zip(*pool.map(trial,range(BANKS)))
    print('Offsets',MUS,'observed',np.mean(means))
    rows=[r for group in groups for r in group]
    replay(rows)
    save('damage_banks.csv','bank mode arm loss mask decoder words bits top_energy cell0_energy',rows)
    report(rows)
