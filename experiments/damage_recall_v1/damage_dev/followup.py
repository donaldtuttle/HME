"""After viewing development results, check the low-load random-loss pattern on fresh fixtures."""
from damage import (HERE, RHO, N, np, bank, read, decode, increment, qr, PackedReal,
                    real_phase, RevisedField, ProcessPoolExecutor, csv, digest, json)

def zones(seed):
    return np.random.default_rng(seed).choice([-1.,1.],size=(N,N))

def experiment(idx):
    keys,v,noisy,_=bank(6100000+idx)
    f=RevisedField()
    p=PackedReal()
    n=64
    seed=5200+idx
    states={a:np.zeros((N,N),complex) for a in ('fft','orthogonal','signed_fft','direct')}
    for i in range(n):
        f.write(keys[i],v[i])
        p.write(keys[i],v[i])
        d=increment(keys[i],v[i])
        states['fft']+=np.fft.fft2(d,norm='ortho')
        states['signed_fft']+=np.fft.fft2(zones(seed)*d,norm='ortho')
        states['direct']+=d
        l,r=qr(seed)
        states['orthogonal']+=l@d@r.T
        del l,r,d
    states['wl1']=f.patch_copy()
    states['packed']=np.concatenate((p.sym,p.cross.ravel(),[0.])).view(complex)
    result=[]
    x=real_phase(noisy[:n])
    ref=x@p.fit().T
    for arm,raw in states.items():
        order=np.random.default_rng([6200000,idx,raw.size]).permutation(raw.size)
        for percent in (0,5,10):
            a=raw.copy(order='C')
            erased=order[:int(np.rint(a.size*percent/100))]
            a.flat[erased]=0
            if arm=='signed_fft':
                g,c=read(zones(seed)*np.fft.ifft2(a,norm='ortho'),'direct',seed)
            else:
                g,c=read(a,arm,seed)
            for method,yhat in decode(g,c,n,x):
                if percent==0 and method=='ridge' and np.max(abs(yhat-ref))>=1e-8:
                    raise AssertionError('intact')
                ok=(yhat>=0)==(v[:n]>0)
                result.append([idx,arm,percent,method,int(ok.all(1).sum()),int(ok.sum()),
                               float(np.sqrt(((yhat-v[:n])**2).mean())),int(0 in erased)])
    return result

if __name__=='__main__':
    plan={'status':'exploratory follow-up, no pooling or retuning','banks':128,'n':64,
          'random_loss_percent':[0,5,10],'hash':digest(HERE/'followup.py'),
          'primary_script':digest(HERE/'damage.py')}
    (HERE/'followup_plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    with (HERE/'followup.csv').open('w',newline='') as stream:
        writer=csv.writer(stream,lineterminator='\n')
        writer.writerow('bank arm loss decoder whole bits rmse zero_index_erased'.split())
        with ProcessPoolExecutor(max_workers=6) as pool:
            for j,rows in enumerate(pool.map(experiment,range(128))):
                writer.writerows(rows)
                if j%16==15:print(j+1,flush=True)
