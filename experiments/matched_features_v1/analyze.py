"""Rebuild all capacity estimates from the compact per-query decision log."""

import argparse
import gzip
import struct
from pathlib import Path

from features import BYTES, LOADS, MODELS, np, require, write_rows
from tune import locked

CUES = ("noisy", "clean")
CONTRASTS = [
    ("real201", "hme97"), ("real97", "hme97"), ("real201", "real97"),
    ("real194", "phase194"), ("phase194", "hme97"), ("real194", "real97"),
    ("real201", "real194"),
]


def unpack(folder):
    """Each cell has two bit counts, then one success flag per query, MSB first."""
    data = {(m, c): np.zeros((128, 225, 3), dtype=np.int64)
            for m in MODELS for c in CUES}
    with gzip.open(folder / "decisions.bin.gz", "rb") as f:
        for bank in range(128):
            for model in MODELS:
                for i, n in enumerate(range(32, 257)):
                    for cue in ("clean", "noisy"):
                        bits, shifted = struct.unpack("<HH", f.read(4))
                        block = np.frombuffer(f.read((n+7)//8), dtype=np.uint8)
                        mask = np.unpackbits(block)
                        require(len(mask) >= n and not mask[n:].any(), "invalid padding")
                        hits = int(mask[:n].sum())
                        require(64*hits <= bits <= 63*n+hits and shifted <= 64*n, "bit bounds")
                        data[model, cue][bank, i] = (hits, bits, shifted)
        require(not f.read(1), "trailing data")
    return data


def capacity(hits, pct=90):
    failed = hits*100 < pct*128*LOADS
    return np.where(failed.any(axis=-1), 31 + failed.argmax(axis=-1), 256)


def interval(draws):
    return np.quantile(draws, [0.025, 0.975], method="nearest")


def analyze(folder, out):
    selected = locked(folder)["selected"]
    scores = unpack(folder)
    # The same bank multiplicities apply to every load, method and cue.
    gen = np.random.default_rng(91823021)
    samples = gen.integers(128, size=(10000, 128))
    weights = np.array([np.bincount(row, minlength=128) for row in samples], float)
    denom = 128*LOADS
    tables, curves, paired = [], [], []
    for cue in CUES:
        caps, boot = {}, {}
        for model in MODELS:
            bank_data = scores[model, cue]
            hits, bits, shifted = bank_data.sum(0).T
            cap = int(capacity(hits))
            resampled = weights @ bank_data[:, :, 0].astype(float)
            caps[model] = cap
            boot[model] = capacity(resampled)
            lo, hi = interval(boot[model])
            point_lo, point_hi = np.quantile(resampled/denom, [.025, .975], axis=0)
            null = shifted.sum()/(64*denom.sum())
            require(0.47 <= null <= 0.53, "shifted labels check")
            later = (LOADS > cap) & (10*hits >= 9*denom)
            tables.append(dict(method=model, cue=cue, bytes=BYTES[model], rho=selected[model],
                               cap90=cap, lo95=lo, hi95=hi, cap95=int(capacity(hits, 95)),
                               cap50=int(capacity(hits, 50)), later_passes=int(later.sum()),
                               shifted_bit_rate=null))
            for j, n in enumerate(LOADS):
                curves.append(dict(method=model, cue=cue, n=n, hits=hits[j], trials=denom[j],
                                   exact=hits[j]/denom[j], lo95=point_lo[j], hi95=point_hi[j],
                                   bit_rate=bits[j]/(64*denom[j])))
        for a, b in CONTRASTS:
            lo, hi = interval(boot[a] - boot[b])
            paired.append(dict(cue=cue, contrast=a+"-"+b, units="memories",
                               estimate=caps[a]-caps[b], lo95=lo, hi95=hi))
        gap = caps["real201"]-caps["hme97"]
        if gap > 0:
            delta = boot["real201"]-boot["hme97"]
            positive = delta > 0
            ratio = (boot["real201"]-boot["real97"])[positive]/delta[positive]
            lo, hi = np.quantile(ratio, [.025, .975])
            paired.append(dict(cue=cue, contrast="gap_removed", units="fraction",
                               estimate=(caps["real201"]-caps["real97"])/gap, lo95=lo, hi95=hi))
    out.mkdir(exist_ok=True, parents=True)
    for name, rows in (("summary", tables), ("rates", curves), ("paired", paired)):
        write_rows(out/(name+".csv"), rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    analyze(args.folder, args.out)
