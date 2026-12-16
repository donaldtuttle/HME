"""Shift structure. See HME-Shift-Protocol.md. Python 3.12, NumPy 2.3.5."""
import os
for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS",
            "BLIS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[key] = "1"

import argparse
import ast
import csv
import datetime as dt
import gc
import hashlib
import importlib.util
import json
import platform
import struct
import sys
import time
from pathlib import Path

import numpy as np
from numpy.fft import irfft, rfft

HERE = Path(__file__).resolve().parent
PIN = "dc37eac4de61ad6d57fb246d2a3c0f39afa50b22"
HASHES = {"hme_engine.py": "080a20056c6c5c88e49c6307845277002ad2091a6a1d7dec66961317bc2c0167",
          "experiments/rec2_v1/evaluate.py": "d3fe1c47376570e89aa460c457deefaaa19131275acbebbce842040a7bb9d044"}
B, T, D, P, M, N, L = 128, 64, 43, 17, 8, 136, 90
SIG = [0.0, 0.35, 1.0, 2.0]
ARMS = ("field_lag", "plain_lag", "field_power", "plain_power", "field_pos",
        "plain_raw", "field_fft", "plain_fft", "signed_fft")
FAMILY = ("independent", "reflection")
HEADER = struct.Struct("<8s5Q")
VALID = np.arange(1-P, P)
TOEP = abs(np.subtract.outer(np.arange(D), np.arange(D)))
BUDGET = 266304

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def check(test, msg):
    if not test:
        raise ValueError(msg)

def source_writers(source):
    if source is None:  # Portable version for a second replay without the repository
        def pooled(x):
            ext = np.pad(x, (D-1, D-1))
            all_shifts = np.lib.stride_tricks.sliding_window_view(ext, D)
            return all_shifts.T @ all_shifts / D
        def unpooled(x):
            z = np.fft.fft(x/np.linalg.norm(x))
            a = np.fft.ifft2(z[:,None]*z.conj())
            return a/np.linalg.norm(a)
        return pooled, unpooled
    for name, digest in HASHES.items():
        check(sha(source/name) == digest, "Reference changed: " + name)
    spec = importlib.util.spec_from_file_location("hme_engine", source/"hme_engine.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    engine = mod.HME(config=mod.HMEConfig(memory_size=D, encoding_resolution=D,
                                          use_hann_window=False, normalize_patterns=True))
    # Isolate only this pinned function. Do not run REC-2 registration or draw its seeds.
    path = source/"experiments/rec2_v1/evaluate.py"
    node, = [n for n in ast.parse(path.read_bytes()).body
             if isinstance(n, ast.FunctionDef) and n.name == "shift_sum"]
    scope = {"np": np}
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(path), "exec"), scope)
    return lambda x: scope["shift_sum"](x[None,:])/D, lambda x: engine._generate_pattern(x)[1]

def place(motifs, starts):
    a = np.zeros((len(starts),D))
    a[np.arange(len(a))[:,None], starts[:,None] + np.arange(27)] = motifs
    return a

def bank(f, b):
    rng = np.random.default_rng([163202612, f, b])
    base = np.tile(np.arange(1,10),3)
    motifs = np.array([rng.permutation(base)*rng.choice([-1,1], size=27)
                       for _ in range(8 if f == 0 else 4)])
    if f:
        motifs = np.vstack((motifs, motifs[:,::-1]))[rng.permutation(8)]
    starts = rng.integers(17, size=8)
    codes = rng.permutation(136)
    labels, qstarts = codes//17, codes%17
    noise = rng.standard_normal((136,43))
    return (place(motifs, starts), place(motifs[labels], qstarts), noise,
            np.column_stack((labels, qstarts - starts[labels])).astype("i1"))

def norm_rows(x):
    return x/np.linalg.norm(x, axis=1, keepdims=True)

def from_patch(a):
    # Sum columns of x x[-j] / ||x||^2. The signed motif sum is odd.
    return norm_rows(a.real.sum(axis=2))

def power(x):
    return np.abs(rfft(x, L))**2

def norm_power(p):
    w = p.copy()
    w[...,1:-1] *= 2
    return w / np.sqrt(np.sum(w*p, axis=-1, keepdims=True))

def power_cache(a):
    lags = a[:,0,:]
    both = np.zeros((len(a),L))
    both[:,:D], both[:,1-D:] = lags, lags[:,1:][:,::-1]
    return norm_power(rfft(both).real)

def lag_scale(rows):
    s = rows.copy()
    s[:,1:] *= 2
    return 1/np.sqrt(np.sum(s*rows, axis=-1))

def query_lag(rows, inv_norm, q):
    ac = irfft(power(q),L)[:D]
    w = ac.copy()
    w[1:] *= 2
    return (rows @ w) * (inv_norm/np.sqrt(ac @ w))

def query_power(cache, q):
    p = power(q)
    u = p*p
    return (cache @ p)/np.sqrt(u.sum()+u[1:-1].sum())

def spectra(x):
    return rfft(x, L).conj()

def correlate(cache, q, signed):
    # Positive displacement means the query moved right.
    a = irfft(cache * rfft(q,L), L)[:,VALID]
    return a if signed else np.abs(a)

class Reader:
    """In-memory index. Data arrays and 48-byte header are the only bank inputs."""
    __slots__ = ("header", "data", "i")
    def __init__(self, i, *arr):
        self.i = i
        self.data = tuple(np.array(a, copy=True, order="C") for a in arr)
        self.header = HEADER.pack(b"SHIFT001", i, M, D, P, L)
        for a in self.data:
            check(a.flags.owndata and a.dtype in (np.float64, np.complex128), "unexpected array")
            a.flags.writeable = False
        check(self.bytes() <= BUDGET, "over budget")
    def bytes(self):
        return len(self.header) + sum(a.nbytes for a in self.data)
    def scores(self, raw):
        q = raw/np.linalg.norm(raw)
        i, a = self.i, self.data
        if i == 0:
            return query_lag(a[0][:,0,:], a[1], q)
        if i == 1:
            return query_lag(a[0], a[1], q)
        if i < 4:
            return query_power(a[-1], q)
        if i == 4:
            cache = spectra(from_patch(a[0]))
        elif i == 5:
            cache = spectra(a[0])
        else:
            cache = a[-1]
        return correlate(cache, q, i == 8)
    def pick(self, scores):
        winner = int(np.argmax(np.round(scores, 10)))
        if self.i < 4:
            return winner, 0
        return winner//33, winner%33-16
    def query(self, raw):
        return self.pick(self.scores(raw))

def stores(x, writers, gap):
    pooled, pos = writers
    a = np.stack([pooled(t) for t in x])
    h = np.stack([pos(t) for t in x])
    p = power(x)
    lags = irfft(p,L)[:,:D]/D
    raw = norm_rows(x)
    fx = from_patch(h)
    exact = np.stack([np.correlate(t,t,"full")[D-1:] for t in x])/D
    gap("pool_vs_lags", a, exact[:,TOEP])
    gap("fft_lags", lags, exact)
    gap("rank_one", h, raw[:,:,None]*raw[:,(-np.arange(D))%D][:,None,:])
    gap("template_up_to_sign", fx, raw*np.sign(raw.sum(1))[:,None])
    return [Reader(0, a, lag_scale(a[:,0,:])), Reader(1, lags, lag_scale(lags)),
            Reader(2, a, power_cache(a)), Reader(3, norm_power(p)),
            Reader(4, h), Reader(5, raw), Reader(6, h, spectra(fx)),
            Reader(7, spectra(raw)), Reader(8, spectra(raw))]

def fixture(writers):
    pooled, pos = writers
    motif = np.tile(np.arange(1,10),3).astype(float)
    motif[::4] *= -1
    refs = place(np.tile(motif,(P,1)),np.arange(P))
    states = np.stack([pooled(t) for t in refs])
    check(np.all(states == states[0]), "location leaked")
    check(np.array_equal(pooled(refs[0][::-1]), states[0]), "reflection leaked")
    # Mixed field with two distinct motifs and swapped label assignment.
    other = refs[0].copy()
    other[3] *= -1
    one = states[0]
    two = pooled(other)
    check(not np.array_equal(one,two) and np.array_equal(one+two, two+one), "label collision")
    u = norm_rows(refs)
    out = []
    for x in refs:
        row = from_patch(pos(x)[None,:,:])
        out.append(row[0])
    recovered = np.array(out)
    pairs = 0
    for j, q in enumerate(u):
        truth = j - np.arange(P)
        for x, signed in [(recovered,False), (u,True)]:
            scores = correlate(spectra(x),q,signed)
            exact = np.stack([np.correlate(q,t,"full")[D-P:D+P-1] for t in x])
            check(np.allclose(scores,exact if signed else abs(exact), rtol=0,atol=1e-12),
                  "correlation mismatch")
            check(np.array_equal(np.argmax(scores,axis=1)-16,truth), "shift direction")
        pairs += len(u)
    return dict(distinct_origins=P,distinct_pooled_states=len(np.unique(states,axis=0)),
                identical_query_targets=(8-np.arange(P)).tolist(),
                shift_pairs_per_rule=pairs,reflection_collision=True,
                anonymous_pool_label_permutation_collision=True)

def write_csv(path, rows):
    with path.open("w", newline="") as h:
        writer = csv.DictWriter(h, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

def dump(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True, allow_nan=False)+"\n")

def timing(writers, pred):
    # Keep only current bank and data needed for timing. All setup precedes clock start.
    times = np.empty((T,3,len(ARMS),N), dtype="i8")
    orders = np.empty((T,3,len(ARMS)),dtype="i1")
    g = np.random.default_rng(163202614)
    clock = time.perf_counter_ns
    for b in range(T):
        x, clean, noise, _ = bank(0,b)
        q = clean + SIG[1]*np.sqrt(855/43)*noise
        readers = stores(x,writers,lambda *args: None)
        for reader in readers:
            for row in q[:32]:
                reader.query(row)
        gc.disable()
        try:
            for repeat in range(3):
                order = g.permutation(len(ARMS))
                orders[b,repeat] = order
                for i in order:
                    run = readers[i].query
                    dtimes = times[b,repeat,i]
                    decisions = [None] * N
                    for j, row in enumerate(q):
                        t0 = clock()
                        r = run(row)
                        dtimes[j] = clock()-t0
                        decisions[j] = r
                    check(np.array_equal(decisions, pred[0,b,1,i]), "timing disagrees")
        finally:
            gc.enable()
    return times, orders

def stamp():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def freeze():
    entries = {}
    for line in (HERE/"LOCK.sha256").read_text().splitlines():
        digest, filename = line.split()
        check(sha(HERE/filename) == digest, "frozen file changed: "+filename)
        entries[filename] = digest
    return entries

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source",type=Path)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--no-timing",action="store_true",help="accuracy replay only")
    args = parser.parse_args()
    lock = freeze()
    if hasattr(os,"sched_getaffinity"):
        os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    out = args.out
    out.mkdir(parents=True,exist_ok=False)
    meta = dict(start_utc=stamp(),pin=PIN, lock=lock, reference=HASHES if args.source else None,
                system=platform.platform(),python=sys.version,numpy=np.__version__,
                cpu=platform.processor(),timer=str(time.get_clock_info("perf_counter")),
                affinity=sorted(os.sched_getaffinity(0)) if hasattr(os,"sched_getaffinity") else None,
                mode="pinned writers" if args.source else "portable formula replay",
                arms=ARMS, families=FAMILY, sigmas=SIG, budget=BUDGET)
    try:
        from threadpoolctl import threadpool_info
        meta["pools"] = [{k:v for k,v in pool.items() if k!="filepath"} for pool in threadpool_info()]
    except ImportError:
        pass
    dump(out/"run.json",meta)
    writers = source_writers(args.source)
    checks = fixture(writers)
    gaps,counts,storage = {},[],[]
    def gap(name, a, b):
        z = float(np.max(np.abs(a-b)))
        check(np.isfinite(z), name)
        gaps[name] = max(gaps.get(name,0),z)
    pred = np.empty((2,B,len(SIG),len(ARMS),N,2),dtype="i1")
    truth = np.empty((2,B,N,2),dtype="i1")
    disagreements = np.zeros(6,dtype="i8")
    pairs = [(0,1),(2,3),(0,2),(4,5),(6,7),(4,6)]
    meta["draw_start_utc"] = stamp()
    dump(out/"run.json",meta)
    for f in range(2):
        for b in range(B):
            x, clean, noise, y = bank(f,b)
            truth[f,b] = y
            readers = stores(x,writers,gap)
            if not storage:
                for name,reader in zip(ARMS, readers):
                    storage.append(dict(arm=name, header=len(reader.header),
                                        arrays="+".join(str(a.nbytes) for a in reader.data),
                                        total_bytes=reader.bytes(), headroom=BUDGET-reader.bytes()))
            for s,sigma in enumerate(SIG):
                qs = clean + sigma*np.sqrt(855/43)*noise
                guesses = pred[f,b,s]
                for j,q in enumerate(qs):
                    scores = [r.scores(q) for r in readers]
                    for i,r in enumerate(readers):
                        guesses[i,j] = r.pick(scores[i])
                    for a,c in pairs:
                        gap(ARMS[a]+"_vs_"+ARMS[c],scores[a],scores[c])
                for k,(a,c) in enumerate(pairs):
                    disagreements[k] += np.any(guesses[a] != guesses[c],axis=1).sum()
                for name, answer in zip(ARMS,guesses):
                    eq = answer == y
                    counts.append(dict(family=FAMILY[f],bank=b,sigma=sigma,arm=name,n=N,
                        identity=int(eq[:,0].sum()),shift=int(eq[:,1].sum()),joint=int(eq.all(1).sum())))
            if (b+1)%32==0:
                print(stamp(), FAMILY[f], b+1, "of", B,flush=True)
    np.savez_compressed(out/"decisions.npz",pred=pred,truth=truth)
    write_csv(out/"counts.csv",counts)
    write_csv(out/"storage.csv",storage)
    checks["worst_absolute_gaps"] = gaps
    checks["disagreements"] = {ARMS[a]+"_vs_"+ARMS[c]:int(z)
                                for (a,c),z in zip(pairs,disagreements)}
    checks["valid"] = max(gaps.values()) < 1e-9 and not disagreements.any()
    dump(out/"checks.json", checks)
    if not args.no_timing:
        meta["timing_start_utc"] = stamp()
        ns, order = timing(writers,pred)
        np.savez_compressed(out/"timing.npz",ns=ns,order=order)
    meta["finish_utc"] = stamp()
    dump(out/"run.json",meta)
    print(meta["finish_utc"], "finished", checks["valid"],flush=True)
    check(checks["valid"], "identity gate failed, inspect checks.json")

if __name__ == "__main__":
    main()
