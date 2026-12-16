"""Select a separate fixed coefficient for each model before the test run."""

import argparse
import io
import gzip
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from features import (HERE, LOADS, MODELS, SOURCE, TEST_SEED, TUNE_SEED,
                      data, digest, encode, np, pack, require, write_rows)

COARSE = list(range(-600, 101, 25))


def plan_hash():
    sha = digest(HERE / "PROTOCOL.md")
    require(sha == (HERE / "PROTOCOL.sha256").read_text().split()[0], "changed plan")
    return sha


def train(job):
    bank, model, grid = job
    k, v, _, q = data(TUNE_SEED + bank)
    phase = model == "hme97"
    x = encode(k, model)
    values = pack(v) if phase else v
    cues = encode(q, model)
    penalties = np.array([10**(j/100) for j in grid])
    result = np.empty((len(grid), len(LOADS)), np.uint16)
    truth = v > 0
    for pos, n in enumerate(LOADS):
        # One eigensolve gives the full positive ridge path at this prefix.
        gram = x[:n].T @ x[:n].conj()
        cross = values[:n].T @ x[:n].conj()
        w, u = np.linalg.eigh(gram)
        inv = 1.0 / (w + penalties[:, None]*(gram.trace().real / len(w)))
        left = (cross @ u)[None, :, :] * inv[:, None, :]
        right = u.conj().T @ cues[:n].T
        out = (left @ right).transpose(0, 2, 1)
        if phase:
            ok = ((out.real >= 0) == truth[:n, :32]).all(2)
            ok &= ((out.imag >= 0) == truth[:n, 32:]).all(2)
        else:
            ok = ((out >= 0) == truth[:n]).all(2)
        result[:, pos] = ok.sum(1)
    return bank, model, grid, result


def rank_candidates(raw):
    rows = []
    for j, table in raw.items():
        counts = table.sum(0)
        miss = np.flatnonzero(counts*10 < 9*32*LOADS)
        cap = int(LOADS[miss[0]]-1) if len(miss) else 256
        rows.append(dict(j=j, rho=10**(j/100), capacity=cap,
                         mean_noisy=float((counts/(32*LOADS)).mean()),
                         coarse=int(j in COARSE)))
    return sorted(rows, key=lambda r: (-r["capacity"], -r["mean_noisy"], r["j"]))


def refine(j):
    return [j+i for i in (-20, -15, -10, -5, 5, 10, 15, 20) if -600 <= j+i <= 100]


def save(out, raw):
    ranks, selected = [], {}
    datafile = io.StringIO()
    datafile.write("method,j,bank," + ",".join(map(str, LOADS)) + "\n")
    for model in MODELS:
        entries = rank_candidates(raw[model])
        for rank, row in enumerate(entries, 1):
            ranks.append(dict(method=model, rank=rank, **row))
        selected[model] = entries[0]["rho"]
        for j, scores in sorted(raw[model].items()):
            for r, hits in enumerate(scores):
                datafile.write(f"{model},{j},{r}," + ",".join(map(str, hits)) + "\n")
        print("Tuned", model, entries[0], flush=True)
    (out / "tuning_hits.csv.gz").write_bytes(gzip.compress(datafile.getvalue().encode(), mtime=0))
    write_rows(out / "candidates.csv", ranks)
    lock = dict(protocol_sha256=plan_hash(), selected=selected, source=SOURCE,
                tuning_seeds=[TUNE_SEED, TUNE_SEED+31], heldout_seeds=[TEST_SEED, TEST_SEED+127],
                hashes={name: digest(out/name) for name in ("tuning_hits.csv.gz", "candidates.csv")})
    (out / "lock.json").write_bytes((json.dumps(lock, indent=2)+"\n").encode())
    (out / "lock.sha256").write_bytes((digest(out/"lock.json")+"  lock.json\n").encode())


def locked(out):
    require(digest(out/"lock.json") == (out/"lock.sha256").read_text().split()[0], "lock changed")
    lock = json.loads((out/"lock.json").read_text())
    require(lock["protocol_sha256"] == plan_hash() and lock["source"] == SOURCE, "plan mismatch")
    for name, sha in lock["hashes"].items():
        require(digest(out/name) == sha, "changed tuning evidence")
    return lock


def run(out, jobs):
    plan_hash()
    out.mkdir(parents=True, exist_ok=False)
    raw = {m: {} for m in MODELS}
    grids = {m: COARSE for m in MODELS}
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for stage in ("coarse", "fine"):
            for model in MODELS:
                for j in grids[model]:
                    raw[model][j] = np.full((32, len(LOADS)), 65535, np.uint16)
            tasks = [(r, m, grids[m]) for r in range(32) for m in MODELS]
            for step, (r, m, js, a) in enumerate(pool.map(train, tasks), 1):
                for j, arr in zip(js, a):
                    raw[m][j][r] = arr
                if step % 20 == 0:
                    print(stage, step, "of", len(tasks), flush=True)
            if stage == "coarse":
                for m in MODELS:
                    grids[m] = refine(rank_candidates(raw[m])[0]["j"])
    save(out, raw)
    print("Locked", locked(out)["selected"], digest(out/"lock.json"), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--jobs", type=int, default=4)
    args = p.parse_args()
    run(args.out, args.jobs)
