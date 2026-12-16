"""Recompute frontiers and paired, whole-bank intervals from recorded hit counts."""
from sweep import np, HERE, METHODS, LAYOUTS, FULL, LOADS, LOSS, BANKS
from common import bootstrap
import csv,sys

def save(name,header,rows):
    with (HERE/name).open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header.split())
        w.writerows(rows)

def read(filename):
    with (HERE/filename).open() as stream:
        return list(csv.DictReader(stream))

def high(loads, ok):
    return int(loads[ok][-1]) if ok.any() else None

def prefix(loads,ok):
    return high(loads,np.logical_and.accumulate(ok))

def analyze(label):
    archive=np.load(HERE/(label+'.npz'))
    counts=archive['counts']
    n=archive['loads']
    assert tuple(archive['methods'])==METHODS and tuple(archive['layouts'])==LAYOUTS
    assert tuple(n)==(FULL if label=='sweep' else LOADS)
    assert counts.shape==((BANKS if label=='sweep' else 96),len(n),2,3,6,2)
    assert archive['max_intact_err'].max()<1e-9
    assert np.array_equal(counts[:,:,0,0],counts[:,:,1,0])
    if label=='replay':
        assert np.array_equal(counts[:,:,0,:,:,0],np.load(HERE/'probe_counts.npy'))
    B=len(counts)
    hits=counts[...,0].sum(axis=0)
    bits=counts[...,1].sum(axis=0)
    assert np.all(hits*64<=bits)
    assert np.all(bits<=63*B*n[:,None,None,None]+hits)
    threshold=(10*hits>=9*B*n[:,None,None,None])
    rows=[]
    frontier=[]
    for i,layout in enumerate(LAYOUTS):
        for m,method in enumerate(METHODS):
            for p,loss in enumerate(LOSS):
                pass_one=threshold[:,i,p,m]
                passed=threshold[:,i,:p+1,m].all(axis=1)
                for j,load in enumerate(n):
                    total=B*load
                    w=hits[j,i,p,m]
                    b=bits[j,i,p,m]
                    rows.append([layout,method,loss,load,total,w,b,w/total,b/(total*64),int(passed[j])])
                last=high(n,passed)
                start=prefix(n,passed)
                later=[str(x) for x in n[passed] if start is None or x>start]
                frontier.append([layout,method,loss,high(n,pass_one),last,start,' '.join(later)])
    save(label+'_curves.csv','layout decoder pct_loss writes words hits bit_hits recall bit_recall joint_pass',rows)
    if label=='sweep':
        save('frontiers.csv','layout decoder pct_loss standalone_max joint_max joint_prefix_end later_passing_loads',frontier)
        for x in frontier: print(*x)
    j=list(n).index(172)
    # For every column, resample exactly the same banks.
    obs=counts[:,j,:,:,:,0]/172
    obs=np.concatenate([obs,obs[:,1:]-obs[:,:1]],axis=1)
    ci=bootstrap(np.random.default_rng(7780000),obs.reshape(B,-1)).reshape(2,3,3,6)
    at=[]
    for i,rep in enumerate((*LAYOUTS,'field-minus-packed')):
        for m,method in enumerate(METHODS):
            for p,loss in enumerate(LOSS):
                at.append([rep,method,loss,obs[:,i,p,m].mean(),*ci[:,i,p,m]])
    save(label+'_172.csv','arm decoder pct_loss rate_or_difference low high',at)
    print(label,'rates at 172',np.round(obs.mean(0)*100,4))
    return {int(seed):list(map(int,two)) for seed,two in zip(archive['seeds'],counts[:,j,0,0,0,:])}

def check_code(name,banks,ref=None):
    rows=read('coded_'+name+'.csv')
    off={'validation':7750000,'probe':7500000,'previous':142530000}[name]
    r={(int(a['seed']),int(a['erased'])):a for a in rows}
    assert len(r)==len(rows)==3*banks+16
    rates=[]
    for j in range(banks):
        seed=off+j
        if j<8:
            assert r[seed,847]['status']=='rejected'
        for count in [0,166,832]+([846] if j<8 else []):
            cell=r[seed,count]
            assert cell['status']=='identical'
            hits=[int(cell[x]) for x in ['word_hits','bit_hits']]
            if count==0:
                intact=hits
                rates.append(hits[0])
            assert hits==intact
            if ref is not None:
                assert ref[seed]==hits
    if name=='previous': assert sum(rates)==317684
    obs=np.array(rates)/172
    ci=bootstrap(np.random.default_rng(7780000),obs)
    return [name,banks,172*banks,sum(rates),obs.mean(),*ci,3*banks+8,8]

if __name__=='__main__':
    rep=analyze('replay')
    val=analyze('sweep')
    if '--sweep-only' not in sys.argv:
        rows=[check_code('probe',96,rep),check_code('validation',128,val),check_code('previous',2048)]
        save('coded_summary.csv','cohort banks words hits_per_loss recall_per_loss low high exact_payloads rejected_847',rows)
        print(rows)
