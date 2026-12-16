"""Run the five locked readouts on identical held-out banks, one write at a time."""

import argparse
import csv
import gzip
import hashlib
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from features import (BYTES, HERE, MODELS, TEST_SEED, data, encode, np,
                      pack, require)
from tune import locked

PINS = {
    "hme_engine.py": "080a20056c6c5c88e49c6307845277002ad2091a6a1d7dec66961317bc2c0167",
    "hme_consolidation.py": "6daa108f59208c88c7b59e119cb66273cc8faa229a816a5f1e624776912340f0",
}


def load_adapter(root):
    global adapter
    for name, sha in PINS.items():
        raw = (root/name).read_bytes().replace(b"\r\n", b"\n").rstrip() + b"\n"
        require(hashlib.sha256(raw).hexdigest() == sha, "unrecognized source " + name)
    sys.path.insert(0, str(root))
    from hme_consolidation import ConsolidatingMemory
    for name in PINS:
        path = Path(sys.modules[name[:-3]].__file__).resolve()
        require(path == (root/name).resolve(), "unexpected imported module")
    adapter = ConsolidatingMemory


def decode(gram, cross, q, rho):
    system = gram.copy()
    system.flat[::len(gram)+1] += rho*gram.trace().real/len(gram)
    weights = np.linalg.solve(system, cross.conj().T).conj().T
    y = (weights @ q.T).T
    if np.iscomplexobj(y):
        y = np.hstack([y.real, y.imag])
    require(np.isfinite(y).all(), "non-finite prediction")
    return y >= 0


def states(model, keys, values):
    """Yield one unregularized snapshot per evaluated prefix. No past pairs in state."""
    if model == "hme97":
        field = adapter(dimension=129, memory_size=129, use_hann_window=False, decay=0.0)
        field.consolidate()
    else:
        d = int(model.removeprefix("real").removeprefix("phase"))
        tri = np.triu_indices(d)
        upper = np.zeros(len(tri[0]))
        cross = np.zeros((64, d))
        count = np.zeros(1, dtype=np.uint64)
        require(upper.nbytes + cross.nbytes + count.nbytes == BYTES[model], "size")
    for n, (k, v) in enumerate(zip(keys, values), 1):
        z = encode(k, model)
        if model == "hme97":
            u = np.concatenate((z, pack(v)))
            field.write(u, gain=float(np.vdot(u, u).real))
        else:
            upper += np.outer(z, z)[tri]
            cross += np.outer(v, z)
            count[0] += 1
        if n < 32:
            continue
        if model == "hme97":
            report = field.storage_report()
            empty = ("records", "payloads", "patterns", "lineage_nodes", "lineage_edges")
            require(field.consolidated and all(report[b] == 0 for b in empty), "ledger")
            require(report["retained_array_bytes"] == BYTES[model], "field size")
            require(field.write_count == n and abs(field.weight_mass-161*n) < 1e-7, "writes")
            # Match the unnormalized sums used by the real controls.
            moment = field.moment() * field.weight_mass
            yield n, moment[:97, :97], moment[97:, :97]
        else:
            require(count[0] == n, "count")
            gram = np.empty((d, d))
            gram[tri] = gram[tri[::-1]] = upper
            yield n, gram, cross


def run_bank(job):
    r, selected = job
    k, v, clean, noisy = data(TEST_SEED + r)
    require(np.allclose(np.linalg.norm(k, axis=1), 8, rtol=0, atol=1e-12), "key lengths")
    rows = []
    decisions = bytearray()
    hashes = hashlib.sha256()
    for model in MODELS:
        rho = selected[model]
        for n, gram, cross in states(model, k, v):
            cues = encode(np.vstack([clean[:n], noisy[:n]]), model)
            predictions = decode(gram, cross, cues, rho)
            truth = v[:n] > 0
            shifted = np.roll(truth, 1, axis=0)
            for cue, pred in zip(("clean", "noisy"), np.split(predictions, 2)):
                ok = pred == truth
                hits = ok.all(1)
                bits = int(ok.sum())
                null = int((pred == shifted).sum())
                digest = hashlib.sha256(np.packbits(pred, axis=1).tobytes()).digest()
                hashes.update(digest)
                decisions.extend(struct.pack("<HH", bits, null))
                decisions.extend(np.packbits(hits).tobytes())
                rows.append(dict(bank=r, n=n, method=model, cue=cue, rho=rho,
                                 bytes=BYTES[model], hits=int(hits.sum()), bits=bits,
                                 shifted_bits=null, digest=digest.hex()))
    return rows, bytes(decisions), hashes.hexdigest()


def run(folder, root, jobs):
    selected = locked(folder)["selected"]
    load_adapter(root)
    print("Verified lock", selected, flush=True)
    tasks = [(i, selected) for i in range(128)]
    with (folder/"heldout.csv").open("x", encoding="utf8", newline="") as details, \
            (folder/"predictions.sha256").open("x", newline="\n") as hashes, \
            gzip.GzipFile(folder/"decisions.bin.gz", "xb", mtime=0) as decisions, \
            ProcessPoolExecutor(max_workers=jobs, initializer=load_adapter, initargs=(root,)) as pool:
        for r, (rows, packed, bank_digest) in enumerate(pool.map(run_bank, tasks)):
            if r == 0:
                writer = csv.DictWriter(details, fieldnames=list(rows[0]), lineterminator="\n")
                writer.writeheader()
            writer.writerows(rows)
            hashes.write(f"{bank_digest}  bank-{r:03d}\n")
            decisions.write(packed)
            if (r+1) % 8 == 0:
                print(r+1, "of 128 banks", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--hme", type=Path, default=HERE.parents[1])
    p.add_argument("--jobs", type=int, default=4)
    args = p.parse_args()
    run(args.folder, args.hme.resolve(), args.jobs)
