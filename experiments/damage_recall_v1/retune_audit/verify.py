"""Independent normal-equation check and an intercept diagnostic on the same banks."""
from pathlib import Path
import os, sys, csv
from concurrent.futures import ProcessPoolExecutor

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "center_check"))
from common import d, np, MUS

LOADS = (170,171,172)
def save(name, header, rows):
    with (HERE/name).open("w", newline="") as output:
        writer=csv.writer(output,lineterminator="\n")
        writer.writerow(header.split())
        writer.writerows(rows)

def hits(pred, vals):
    assert np.isfinite(pred).all()
    return ((pred>=0)==(vals>0)).all(axis=1).sum()

def direct(seed):
    k,v,q,_=d.bank(int(seed))
    z,u=d.real_phase(k[:172]),d.real_phase(q[:172])
    offset=np.r_[np.full(97,MUS["sphere"]),np.zeros(97)]
    out=[]
    for n in LOADS:
        penalty=np.eye(194)*(.01*n/2)
        Y=v[:n]
        row=[]
        affine=[]
        for m in (0.,offset):
            X=z[:n]-m
            Q=u[:n]-m
            scores=Q@np.linalg.solve(X.T@X+penalty,X.T@Y)
            row.append(hits(scores,Y))
            # Intercept is fitted without penalty. This is a separate model.
            # No query-side sample averages are used.
            avg=X.mean(axis=0)
            means=Y.mean(axis=0)
            A=X-avg
            W=np.linalg.solve(A.T@A+penalty,A.T@(Y-means))
            affine.append((Q-avg)@W+means)
        assert np.array_equal(affine[0]>=0,affine[1]>=0)
        error=np.max(abs(affine[0]-affine[1]))
        assert error<1e-9
        out.append((*row,hits(affine[0],Y),error))
    return out

def main():
    with np.load(HERE/'trials.npz') as f:
        tune=f['tune']
        test=f['test']
        seeds=f['seeds']
        grid=f['grid']
        sel=f['best']
        assert tuple(f['loads'])==LOADS and tuple(f['modes'])==('raw','sphere')
    assert tuple(tune.shape)==(128,2,3,21) and tuple(test.shape)==(2048,2,3,21)
    assert np.array_equal(seeds, np.arange(142530000,142532048))
    # Use explicit per-mode summation, separately from the fitting program.
    good=np.stack([tune[:,mode,:,:].reshape(-1,len(grid)).sum(axis=0) for mode in range(2)])
    bad=np.stack([tune[:,:,load,:].reshape(-1,len(grid)).sum(axis=0) for load in range(3)])
    assert np.array_equal(good.argmax(axis=1),sel) and grid[sel].tolist()==[-200,-200]
    assert grid[bad.argmax(axis=1)][:2].tolist()==[-195,-200]
    save("selection.csv","log10_rho raw_pooled_loads centered_pooled_loads pooled_modes_170 pooled_modes_171 pooled_modes_172",
         ((j/100,*good[:,i],*bad[:,i]) for i,j in enumerate(grid)))
    fixed=np.flatnonzero(grid==-205).item()
    with np.load(d.ST/"evidence"/"boundary.npz") as archive:
        assert np.array_equal(seeds,archive['seeds'])
        assert np.array_equal(archive['counts'][:,0,:,0],test[:,0,:,fixed])
    with (HERE.parent/'center_check/boundary_banks.csv').open() as stream:
        cells=np.array([[int(r[k]) for k in ['seed','load','raw','sphere']] for r in csv.DictReader(stream)])
    assert np.array_equal(cells[:,0],np.repeat(seeds,3))
    assert np.array_equal(cells[:,1],np.tile(LOADS,len(seeds)))
    assert np.array_equal(cells[:,2:].reshape(-1,3,2).transpose(0,2,1),test[:,:,:,fixed])
    with ProcessPoolExecutor(max_workers=int(os.getenv("JOBS",5))) as pool:
        results=np.array(list(pool.map(direct,seeds,chunksize=8)))
    assert np.array_equal(results[:,:,:2].transpose(0,2,1),test[:,:,:,sel[0]])
    print("All raw and centered counts matched at both fixed and retuned penalties.")
    print("Max absolute difference between affine predictions:",results[:,:,3].max())
    save("independent.csv","seed load raw centered affine max_affine_error",
         ((s,n,*map(int,row[:3]),row[3]) for s,bank in zip(seeds,results) for n,row in zip(LOADS,bank)))
    rng=np.random.default_rng(3)
    summary=[]
    for i,n in enumerate(LOADS):
        obs=results[:,i,:3]
        total=n*len(seeds)
        gap=(obs[:,1]-obs[:,0])*100/n
        ci=np.percentile(np.concatenate([gap[rng.integers(len(seeds),size=(100,len(seeds)))].mean(axis=1) for _ in range(40)]),[2.5,97.5])
        counts=obs.sum(axis=0).astype(int)
        record=[n,total,*counts,*(counts/total*100),gap.mean(),*ci]
        print(*record)
        summary.append(record)
    save("results.csv","load words raw_hits centered_hits affine_hits raw_pct centered_pct affine_pct centered_minus_raw_pp paired95_low_pp paired95_high_pp",summary)

if __name__=="__main__":
    main()
