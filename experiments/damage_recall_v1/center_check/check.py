"""Post-run checks. Verify reported figures, replay a small intact residual sample at 171."""
from common import d, np, MUS, inc, save, csv, HERE
from centered import mean_pattern, pack, TRI, ARMS

def read_csv(name):
    with (HERE/name).open() as stream:
        return list(csv.DictReader(stream))

def check_report():
    target={'direct':(64.83,97.86,12.32,68.29),'packed':(79.47,97.22,27.37,70.96),'fft':(87.37,95.90,38.29,57.18)}
    summary=read_csv('damage_summary.csv')
    metrics={(r['arm'],int(r['loss']),r['mode']):float(r['word_rate'])*100 for r in summary if r['mask']=='random' and r['decoder']=='truncated'}
    for a,expected in target.items():
        observed=tuple(round(metrics[a,p,m],2) for p in (5,10) for m in ('raw','gaussian'))
        assert expected==observed,(observed,expected)
    assert all(int(r['words'])==0 for r in summary if r['decoder']=='ridge' and int(r['loss'])>0)
    assert len(read_csv('damage_banks.csv'))==128*4*13*2
    target_ci=[(7.90,4.46,10.93),(-1.32,-1.99,-.66),(10.93,8.26,13.46),(-13.78,-15.42,-12.12)]
    for r,expected in zip(read_csv('contrasts.csv'),target_ci):
        observed=tuple(round(100*float(r[key]),2) for key in ('rate_difference','lo','hi'))
        assert expected==observed,(observed,expected)
    for label,N in [('fresh',256),('boundary',2048)]:
        data=read_csv(label+'_banks.csv')
        summary=read_csv(label+'_curve.csv')
        assert len(data)==len(summary)*N
        by_load=np.array([[int(r[k]) for k in MUS] for r in data]).reshape(N,len(summary),3).sum(axis=0)
        compare=np.array([[int(r[k+'_hits']) for k in MUS] for r in summary])
        assert np.array_equal(by_load,compare)
        if label=='fresh':
            passed=by_load*10>=9*np.arange(32,257)[:,None]*N
            assert np.array_equal(passed,np.arange(32,257)[:,None]<=[171,170,170])
        else:
            assert by_load[1].tolist()==[316266,315244,315222]
    print('All 12 comparison cells, four paired differences and intervals, ridge failures and capacity counts verified.')

def verify_residual():
    n=171
    out=[]
    patterns=mean_pattern()
    for seed in range(142530000,142530016):
        k,v,q,_=d.bank(seed)
        X=d.real_phase(k[:n])
        Q=d.real_phase(q[:n])
        G=X.T@X
        C=v[:n].T@X
        raw=Q@np.linalg.solve(G+np.eye(194)*n*d.RHO/2,C.T)
        states={a:np.zeros_like(patterns[a]) for a in ARMS}
        for z,x,label in zip(d.phase(k[:n]),X,v[:n]):
            delta=inc(z,label)-patterns['direct']
            states['direct']+=delta
            states['fft']+=np.fft.fft2(delta,norm='ortho')
            states['packed']+=pack(np.outer(x,x)[TRI],np.outer(label,x))-patterns['packed']
        for a in ARMS:
            g,c=d.read(states[a]+n*patterns[a],a,0)
            assert np.max(abs(g-G))<1e-9 and np.max(abs(c-C))<1e-9
            actual=dict(d.decode(g,c,n,Q))['ridge']
            err=np.max(abs(actual-raw))
            changed=np.count_nonzero((actual>=0)!=(raw>=0))
            assert err<1e-8 and changed==0
            out.append((seed,a,err,changed))
    save('residual_checks.csv','seed arm error changed_signs',out)
    print('16 banks x 3 layouts at 171, zero changed signs. Max absolute score error',max(r[2] for r in out))

if __name__=='__main__':
    check_report()
    verify_residual()
