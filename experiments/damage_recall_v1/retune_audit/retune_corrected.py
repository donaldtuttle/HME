"""Is the intact cost of centering intrinsic, or a ridge-tuning artifact? Tune both on new banks, test on the 2,048 threshold banks."""
import os, sys
for e in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"): os.environ[e]="1"
sys.path.insert(0, sys.argv[1]); sys.path.insert(0, sys.argv[2])
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from damage import bank, real_phase, ST
from common import MUS
J = np.arange(-260, -155, 5); RHOS = 10.0**(J/100); LOADS = (170, 171, 172); MODES = ("raw", "sphere")
def trial(seed):
    k, v, q, _ = bank(int(seed)); out = np.zeros((2, len(LOADS), len(RHOS)), int)
    for a, m in enumerate(MODES):
        X = real_phase(k[:172]).copy(); X[:, :97] -= MUS[m]
        Q = real_phase(q[:172]).copy(); Q[:, :97] -= MUS[m]
        for b, n in enumerate(LOADS):
            w, V = np.linalg.eigh(X[:n].T@X[:n]); L = (v[:n].T@X[:n])@V; Rq = V.T@Q[:n].T
            for c, r in enumerate(RHOS):
                pred = ((L/(w+r*n/2))@Rq).T
                out[a, b, c] = int(((pred >= 0) == (v[:n] > 0)).all(1).sum())
    return out
if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=4) as p:
        tune = np.array(list(p.map(trial, range(7400000, 7400128), chunksize=4)))
        # Axes are bank, mode, load, rho. Pool only banks and loads.
        assert tune.shape == (128, len(MODES), len(LOADS), len(RHOS))
        hits = tune.sum(axis=(0, 2))
        assert hits.shape == (len(MODES), len(RHOS))
        best = hits.argmax(axis=1)
        for a, m in enumerate(MODES):
            print("tuned", m, "log10 rho", J[best[a]]/100, "tuning hits by rho", hits[a].tolist())
        with np.load(ST/"evidence"/"boundary.npz") as z: seeds = z["seeds"]
        assert np.array_equal(seeds, np.arange(142530000, 142532048))
        assert not np.intersect1d(np.arange(7400000,7400128),seeds).size
        test = np.array(list(p.map(trial, seeds, chunksize=8)))
    if os.environ.get('RETUNE_RECORD'):
        np.savez_compressed(os.environ['RETUNE_RECORD'], tune=tune, test=test,
                            seeds=seeds, grid=J, best=best, loads=LOADS, modes=MODES)
    fixed = int(np.where(J == -205)[0][0]); rng = np.random.default_rng(3)
    for b, n in enumerate(LOADS):
        tot = len(seeds)*n
        r_fixed = test[:, 0, b, fixed]; r_t = test[:, 0, b, best[0]]; c_fixed = test[:, 1, b, fixed]; c_t = test[:, 1, b, best[1]]
        print(n, f"raw@-2.05 {100*r_fixed.sum()/tot:.3f}  raw tuned {100*r_t.sum()/tot:.3f}  centered@-2.05 {100*c_fixed.sum()/tot:.3f}  centered tuned {100*c_t.sum()/tot:.3f}")
        d = (c_t - r_t)/n; bs = [d[rng.integers(len(d), size=len(d))].mean() for _ in range(4000)]
        print("   centered tuned - raw tuned: %.3f [%.3f, %.3f] points" % (100*d.mean(), 100*np.percentile(bs, 2.5), 100*np.percentile(bs, 97.5)))
