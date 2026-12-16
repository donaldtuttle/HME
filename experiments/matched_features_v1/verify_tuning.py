"""Check every tuning rank and replay selected tuning prefixes in sample space."""

import argparse
import csv
import gzip
import hashlib
import json
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

if __name__ in ("__main__", "__mp_main__"):
    for variable in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
                     "VECLIB_MAXIMUM_THREADS"):
        os.environ[variable] = "1"

from verify import LOADS, METHODS, features, np, require, unit

CHECK_LOADS = (32, 64, 80, 87, 96, 97, 98, 128, 160, 172, 184, 190, 194, 201, 224, 256)
COARSE = range(-600, 101, 25)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_evidence(folder):
    here = Path(__file__).resolve().parent
    lock = json.loads((folder / "lock.json").read_text())
    require(digest(folder / "lock.json") == (folder / "lock.sha256").read_text().split()[0],
            "lock checksum")
    require(digest(here / "PROTOCOL.md") == lock["protocol_sha256"]
            == (here / "PROTOCOL.sha256").read_text().split()[0], "protocol checksum")
    require(lock["source"] == "6bd9f3f8637cd147513417c28ae089ace5be329b", "source revision")
    require(lock["tuning_seeds"] == [72530000, 72530031]
            and lock["heldout_seeds"] == [82530000, 82530127], "seed ranges")
    require(set(lock["selected"]) == set(METHODS), "model coverage")
    for name in ("tuning_hits.csv.gz", "candidates.csv"):
        require(digest(folder / name) == lock["hashes"][name], name)
    with (folder / "candidates.csv").open(newline="", encoding="utf-8") as stream:
        ranks = list(csv.DictReader(stream))
    require({row["method"] for row in ranks} == set(METHODS), "ranking coverage")
    tables = {m: {} for m in METHODS}
    with gzip.open(folder / "tuning_hits.csv.gz", "rt", newline="", encoding="utf-8") as stream:
        reader = csv.reader(stream)
        require(next(reader) == ["method", "j", "bank", *map(str, LOADS)], "load header")
        for method, index, bank, *counts in reader:
            j, r = int(index), int(bank)
            require(-600 <= j <= 100 and j % 5 == 0 and 0 <= r < 32, "grid or bank")
            if j not in tables[method]:
                tables[method][j] = np.full((32, len(LOADS)), -1, dtype=int)
            cell = tables[method][j][r]
            require(cell[0] == -1 and len(counts) == len(LOADS), "duplicate or truncated row")
            cell[:] = counts
            require(np.all((cell >= 0) & (cell <= LOADS)), "impossible hit count")
    return lock["selected"], ranks, tables


def ranking(method, scores, rows, selected):
    def key(j):
        require((scores[j] >= 0).all(), ("missing tuning bank", method, j))
        rates = scores[j].sum(axis=0) / (32 * np.asarray(LOADS))
        cap = next((n - 1 for n, p in zip(LOADS, rates) if p < 0.90), 256)
        return -cap, -rates.mean(), j

    winner = min(COARSE, key=key)
    grid = set(COARSE) | {j for j in range(winner - 20, winner + 21, 5) if -600 <= j <= 100}
    require(set(scores) == grid, (method, "refinement grid"))
    ordered = sorted(grid, key=key)
    require(len(ordered) == len(rows), (method, "rank count"))
    for rank, (j, row) in enumerate(zip(ordered, rows), 1):
        cap, mean, _ = key(j)
        require(int(row["rank"]) == rank and int(row["j"]) == j
                and float(row["rho"]) == 10 ** (j / 100) and int(row["coarse"]) == (j in COARSE)
                and int(row["capacity"]) == -cap and abs(float(row["mean_noisy"]) + mean) < 1e-12,
                (method, "candidate", rank))
    require(selected == 10 ** (ordered[0] / 100), (method, "locked coefficient"))


def replay(job):
    """One kernel eigendecomposition per load covers all candidate penalties."""
    method, scores, bank, loads = job
    gen = np.random.default_rng(72530000 + bank)
    x = unit(gen.standard_normal((256, 64)))
    v = gen.integers(0, 2, size=(256, 64)) * 2.0 - 1.0
    noisy = unit(x + 0.0125 * gen.standard_normal(x.shape))
    z = features(8 * x, method)
    kernel = z @ z.conj().T
    test = features(16 * noisy, method) @ z.conj().T
    y = v[:, :32] + 1j * v[:, 32:] if method == "hme97" else v
    rho = np.array([10 ** (j / 100) for j in scores])
    for n in loads:
        gram = kernel[:n, :n]
        w, u = np.linalg.eigh(gram)
        penalties = rho * (gram.trace().real / z.shape[1])
        weights = (u.conj().T @ y[:n]) / (w + penalties[:, None])[:, :, None]
        pred = (test[:n, :n] @ u) @ weights
        if np.iscomplexobj(pred):
            pred = np.concatenate((pred.real, pred.imag), axis=2)
        hits = ((pred >= 0) == (v[:n] > 0)).all(axis=2).sum(axis=1)
        expected = [table[bank, n - LOADS.start] for table in scores.values()]
        require(np.array_equal(hits, expected), (method, bank, n, "sample-space replay"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Directory containing the tuning evidence")
    parser.add_argument("--all", action="store_true", help="Replay all tuning banks and loads")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    selected, ranks, tables = read_evidence(args.folder)
    banks, loads = (range(32), LOADS) if args.all else ((0, 31), CHECK_LOADS)
    for method, scores in tables.items():
        ranking(method, scores, [r for r in ranks if r["method"] == method], selected[method])
    print(f"PASS  {len(ranks)} candidates, all grids, ranks, scores, hashes and locked choices", flush=True)
    tasks = [(m, tables[m], b, loads) for b in banks for m in METHODS]
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        list(pool.map(replay, tasks))
    print(f"PASS  {len(ranks) * len(banks) * len(loads):,} tuning counts replayed on {len(banks)} banks")


if __name__ == "__main__":
    main()
