"""Audit held-out scores independently, using NumPy and the local evidence.

This verifier regenerates the examples to solve ridge in sample space. Its
temporary matrices are outside the retained state of either predictor.
"""

import argparse
import gzip
import hashlib
import struct
import json
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

if __name__ in ("__main__", "__mp_main__"):
    for variable in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
                     "VECLIB_MAXIMUM_THREADS"):
        os.environ[variable] = "1"

import numpy as np

METHODS = ("hme97", "real97", "real201", "phase194", "real194")
CUES = ("clean", "noisy")
BANKS = range(128)
LOADS = range(32, 257)
SPOT_BANKS = (0, 1, 31, 63, 95, 127)
SPOT_LOADS = (32, 64, 79, 80, 81, 85, 86, 87, 88, 96, 97, 98, 107, 108, 128,
              160, 172, 180, 184, 188, 189, 190, 192, 194, 201, 221, 222, 240, 256)


def require(ok, detail):
    if not ok:
        raise ValueError(f"Audit failure: {detail}")


def storage(method):
    if method == "hme97":
        return 16 * 129**2 + 48
    d = int(method.removeprefix("real").removeprefix("phase"))
    return 8 * (d * (d + 1) // 2 + 64 * d + 1)


def unit(x):
    return x / np.sqrt((x * x).sum(axis=1, keepdims=True))


def bank(index):
    rng = np.random.default_rng(82530000 + index)
    clean = unit(rng.standard_normal((256, 64)))
    signs = 2.0 * rng.integers(2, size=(256, 64)) - 1.0
    perturbed = unit(clean + rng.standard_normal(clean.shape) * 0.0125)
    return 8 * clean, signs, 16 * perturbed


def features(rows, method):
    """Build each feature directly by coordinate indexing."""
    x = 8 * unit(rows)
    if method.startswith("real"):
        count = int(method[4:]) - 64
        i = np.arange(count) % 64
        lag = np.repeat([17, 29, 1], 64)[:count]
        return np.column_stack((x, x[:, i] * x[:, (i - lag) % 64]))
    pair = (x[:, :33] + x[:, (np.arange(33) - 17) % 64]) / np.sqrt(2.0)
    angles = 1.25 * np.column_stack((x, pair))
    re, im = np.cos(angles), np.sin(angles)
    if method == "hme97":
        return re + 1j * im
    return np.column_stack((re, im))


def dual_predictions(keys, truth, noisy, method, rho, loads):
    """Solve (K + penalty I) A = Y with K indexed by examples."""
    x = features(keys, method)
    y = truth
    if method == "hme97":
        y = truth[:, :32] + 1j * truth[:, 32:]
    kernel = x @ x.conj().T
    query_kernel = features(noisy, method) @ x.conj().T
    scale = kernel.diagonal().real.cumsum() / x.shape[1]
    for n in loads:
        # Every leading submatrix is independent of subsequent writes.
        system = kernel[:n, :n].copy()
        penalty = rho * scale[n - 1]
        system.flat[::n + 1] += penalty
        a = np.linalg.solve(system, y[:n])
        clean_prediction = y[:n] - penalty * a  # equivalent to K @ A
        outputs = np.vstack((clean_prediction, query_kernel[:n, :n] @ a))
        if np.iscomplexobj(outputs):
            outputs = np.column_stack((outputs.real, outputs.imag))
        require(np.isfinite(outputs).all(), (method, n, "nonfinite prediction"))
        yield n, (outputs >= 0).reshape(2, n, 64)


def read_metadata(folder, exhaustive):
    lock_path = folder / "lock.json"
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    lock_hash = (folder / "lock.sha256").read_text().split()[0]
    require(hashlib.sha256(lock_path.read_bytes()).hexdigest() == lock_hash, "lock hash")
    protocol = Path(__file__).with_name("PROTOCOL.md").read_bytes().replace(b"\r\n", b"\n")
    require(hashlib.sha256(protocol).hexdigest() == lock["protocol_sha256"], "protocol hash")
    rho = lock["selected"]
    require(set(rho) == set(METHODS), "locked method names")
    require(all(np.isfinite(v) and v > 0 for v in rho.values()), "locked multipliers")
    hashes = (folder / "predictions.sha256").read_text().splitlines()
    require(len(hashes) == len(BANKS), "bank hashes")
    replay = {}
    total = 0
    with gzip.open(folder / "decisions.bin.gz", "rb") as stream:
        for r in BANKS:
            expected, label = hashes[r].split()
            require(len(expected) == 64 and label == f"bank-{r:03d}", "bank metadata")
            records = {}
            for m in METHODS:
                require(storage(m) <= 266304, "byte cap")
                for n in LOADS:
                    for cue in CUES:
                        bits, shifted = struct.unpack("<HH", stream.read(4))
                        mask = stream.read((n+7)//8)
                        flags = np.unpackbits(np.frombuffer(mask, dtype=np.uint8))
                        require(len(flags) >= n and not flags[n:].any(), "invalid padding")
                        hits = int(flags.sum())
                        require(64*hits <= bits <= 63*n+hits and shifted <= 64*n, "counts")
                        if exhaustive or (r in SPOT_BANKS and n in SPOT_LOADS):
                            records[n, m, cue] = mask, bits, shifted
                        total += 1
            if records:
                replay[r] = records, expected if exhaustive else None
        require(not stream.read(1), "trailing bytes")
    print(f"PASS  {total:,} compact records, coverage, multiplier lock and score bounds",
          flush=True)
    return rho, replay


def replay_bank(job):
    r, rho, (records, expected) = job
    hashes = hashlib.sha256()
    k, v, q = bank(r)
    loads = sorted({key[0] for key in records})
    solves = words = 0
    for m in METHODS:
        for n, predictions in dual_predictions(k, v, q, m, rho[m], loads):
            solves += 1
            target = v[:n] > 0
            shifted = np.roll(target, 1, axis=0)
            for cue, p in zip(CUES, predictions):
                match = p == target
                digest = hashlib.sha256(np.packbits(p, axis=1).tobytes()).digest()
                hashes.update(digest)
                mask = np.packbits(match.all(axis=1)).tobytes()
                observed = (mask, match.sum(), (p == shifted).sum())
                require(observed == records[n, m, cue], ("prediction or score", r, n, m, cue))
                words += n
    require(solves * len(CUES) == len(records), ("incomplete replay", r))
    if expected:
        require(hashes.hexdigest() == expected, (r, "bank prediction hash"))
    return solves, words


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Directory containing the study evidence")
    parser.add_argument("--jobs", type=int, default=4, help="Number of parallel workers")
    parser.add_argument("--all", action="store_true", help="Replay every held-out prediction")
    args = parser.parse_args()
    rho, replay = read_metadata(args.folder, args.all)
    tasks = ((r, rho, records) for r, records in replay.items())
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        totals = list(pool.map(replay_bank, tasks))
    solves, words = map(sum, zip(*totals))
    scope = "full" if args.all else "spot"
    print(f"PASS  {scope} replay of {len(replay)} banks, {solves:,} sample-space solves")
    print(f"PASS  {words:,} decisions and corresponding bit counts")
    if args.all:
        print(f"PASS  {2 * solves:,} prediction digests verified in 128 bank hashes")


if __name__ == "__main__":
    main()
