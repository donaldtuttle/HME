"""Plain lists with signed cosine retrieval under the same retained byte cap."""
import os
for env in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
            "VECLIB_MAXIMUM_THREADS"):
    os.environ[env] = "1"

import csv
from concurrent.futures import ProcessPoolExecutor
import sys

import numpy as np

CAP = 266_304
# Eight bytes for the length. No index or retained key norms.
FORMATS = {"double": (np.float64, False), "double_bits": (np.float64, True),
           "single_bits": (np.float32, True)}
SPLITS = (("archive", 82530000, 128), ("fresh", 102530000, 256),
          ("boundary", 142530000, 2048))


def unit(rows):
    return rows / np.linalg.norm(rows, axis=1, keepdims=True)


def generate(seed, size=256):
    # Preserve the original sequence of three draws, even for shorter prefixes.
    rng = np.random.default_rng(seed)
    x = unit(rng.normal(size=(size, 64)))
    v = 2.0 * rng.integers(2, size=(size, 64)) - 1.0
    noisy = unit(x + rng.normal(scale=0.0125, size=x.shape))
    return 8*x, v, 16*noisy, 16*x


def capacity(name):
    dtype, packed = FORMATS[name]
    row_bytes = 64*np.dtype(dtype).itemsize + (8 if packed else 512)
    return (CAP - 8) // row_bytes


def store_pairs(name, keys, values):
    dtype, packed = FORMATS[name]
    n = len(keys)
    if not (1 <= n <= capacity(name)) or keys.shape != (n, 64) or values.shape != (n, 64):
        raise ValueError("Expected matching 64-column arrays within the list capacity")
    if not np.all((values == 1) | (values == -1)):
        raise ValueError("Expected sign values")
    # Copies own their memory. The caller never supplies a candidate index.
    stored_keys = keys.astype(dtype, copy=True)
    stored_values = np.packbits(values > 0, axis=1) if packed else values.astype(np.float64, copy=True)
    counter = np.array([n], dtype=np.uint64)
    return stored_keys, stored_values, counter


def select(state, queries):
    keys, values, counter = state
    n = int(counter[0])
    # Scores are computed in float64 from the actual stored (possibly rounded) keys.
    # Use one contraction order so identical rows tie even at SIMD block boundaries.
    scores = np.einsum("ik,jk->ij", unit(queries), unit(keys[:n].astype(np.float64, copy=False)),
                       optimize=False)
    winners = np.argmax(scores, axis=1)  # first stored key wins a tie
    result = values[winners]
    if values.dtype == np.uint8:
        result = 2.0*np.unpackbits(result, axis=1) - 1.0
    return result, scores


def evaluate(bank, name, n, cue):
    keys, values, noisy, clean = bank
    state = store_pairs(name, keys[:n], values[:n])
    allocated = sum(x.nbytes for x in state)
    if allocated > CAP or not all(x.flags.owndata for x in state):
        raise AssertionError("List retained the wrong storage")
    q = noisy if cue == "noisy" else clean
    answers, scores = select(state, q[:n])
    # Only the evaluator knows the correct index. Positive margins also certify
    # shorter nested prefixes for which the same row remains in the list.
    targets = scores.diagonal().copy()
    np.fill_diagonal(scores, -np.inf)
    margin = float(np.min(targets - scores.max(axis=1)))
    exact = int(np.all(answers == values[:n], axis=1).sum())
    return allocated, exact, margin


def trial(task):
    split, seed, offset = task
    bank = generate(seed)
    out = []
    for name in FORMATS:
        for n in ((170, 171, 172) if split == "boundary" else (171, 256)):
            for cue in (("noisy",) if split == "boundary" else ("noisy", "clean")):
                out.append(((split, name, n, cue), evaluate(bank, name, n, cue)))
    if split == "fresh":
        # The first 256 observations are byte-for-byte the same as the fresh sweep.
        tail = generate(152530000 + offset, capacity("single_bits") - 256)
        extended = tuple(np.vstack((a, b)) for a, b in zip(bank, tail))
        for name in FORMATS:
            n = capacity(name)
            for cue in ("noisy", "clean"):
                out.append((("extended", name, n, cue), evaluate(extended, name, n, cue)))
    return out


def run():
    tasks = [(group, first+i, i) for group, first, size in SPLITS for i in range(size)]
    rows = {}
    with ProcessPoolExecutor(max_workers=int(os.getenv("JOBS", "4"))) as pool:
        for bank in pool.map(trial, tasks, chunksize=8):
            for key, (used, hits, margin) in bank:
                group, name, n, cue = key
                row = rows.setdefault(key, [used, 0, 0, 0, float("inf")])
                if used != row[0]:
                    raise AssertionError("Inconsistent size")
                row[1] += 1
                row[2] += hits
                row[3] += n
                row[4] = min(row[4], margin)
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["split", "format", "load", "cue", "retained_bytes", "banks",
                     "correct", "queries", "minimum_cosine_margin"])
    for k, v in sorted(rows.items()):
        writer.writerow([*k, *v[:-1], f"{v[-1]:.9f}"])


if __name__ == "__main__":
    run()
