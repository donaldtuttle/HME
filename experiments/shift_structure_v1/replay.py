"""Independent decision replay using full linear correlations and direct dot products."""
import argparse
import json
import os
from pathlib import Path

for variable in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[variable] = "1"

import numpy as np

ARMS = ("field_lag", "plain_lag", "field_power", "plain_power",
        "field_pos", "plain_raw", "field_fft", "plain_fft", "signed_fft")


def regenerate(family, bank):
    gen = np.random.default_rng([163202612, family, bank])
    values = np.tile(np.arange(1, 10), 3)
    shapes = []
    for _ in range(4 if family else 8):
        shapes.append(gen.permutation(values) * gen.choice([-1, 1], size=27))
    if family:
        shapes = np.asarray(shapes + [s[::-1] for s in shapes])[gen.permutation(8)]
    origins = gen.integers(17, size=8)
    idx, positions = np.divmod(gen.permutation(136), 17)
    noise = gen.standard_normal((136, 43))
    def place(label, start):
        return np.pad(shapes[label], (start, 16 - start))
    refs = np.array([place(k, t) for k, t in enumerate(origins)], dtype=float)
    clean = np.array([place(k, t) for k, t in zip(idx, positions)], dtype=float)
    return refs, clean, noise, np.column_stack((idx, positions - origins[idx]))


def unit(rows):
    return rows / np.linalg.norm(rows, axis=1, keepdims=True)


def lags(rows):
    return unit(np.stack([np.correlate(row, row, "full") for row in rows]))


def peak(scores):
    # Columns run through shifts -16..16 inside each successive label.
    winner = np.argmax(scores.round(10), axis=1)
    return np.column_stack((winner // 33, winner % 33 - 16))


def predict(refs, queries):
    q = unit(queries)
    labels = np.argmax((lags(q) @ lags(refs).T).round(10), axis=1)
    pooled = np.column_stack((labels, np.zeros_like(labels)))
    # Positive offset moves the reference to the right. Keep zero boundary.
    shifts = np.stack([np.pad(x, (16, 16))[i:i + 43]
                       for x in unit(refs) for i in range(32, -1, -1)])
    direct = q @ shifts.T
    return np.stack([pooled] * 4 + [peak(abs(direct))] * 4 + [peak(direct)])


def hits(predicted, truth):
    label, shift = (predicted == truth).transpose(2, 0, 1)
    return np.stack([m.sum(axis=1) for m in (label, shift, label & shift)], axis=1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    args = parser.parse_args()
    with np.load(args.results / "decisions.npz", allow_pickle=False) as data:
        pred, truth = data["pred"], data["truth"]
    if pred.shape != (2, 128, 4, 9, 136, 2) or truth.shape != (2, 128, 136, 2):
        raise ValueError("Unexpected decision or truth shape")
    wrong_truth = 0
    wrong = np.zeros(9, dtype=np.int64)
    wrong_counts = np.zeros(9, dtype=np.int64)
    first = None
    for f in range(2):
        for b in range(128):
            x, clean, noise, target = regenerate(f, b)
            wrong_truth += int(np.any(target != truth[f, b], axis=-1).sum())
            for s, sigma in enumerate((0, 0.35, 1, 2)):
                expected = predict(x, clean + sigma * np.sqrt(855 / 43) * noise)
                observed = pred[f, b, s]
                different = np.any(observed != expected, axis=-1)
                wrong += different.sum(axis=1)
                wrong_counts += np.any(hits(expected, target) !=
                                       hits(observed, truth[f, b]), axis=1)
                if first is None and different.any():
                    a, i = map(int, np.argwhere(different)[0])
                    first = dict(family=f, bank=b, sigma=sigma, arm=ARMS[a], query=i,
                                 replay=expected[a, i].tolist(), saved=observed[a, i].tolist())
    report = dict(decisions_per_arm=2 * 128 * 4 * 136, arms=len(ARMS),
                  truth_differences=wrong_truth, first_disagreement=first,
                  decision_differences=dict(zip(ARMS, wrong.tolist())),
                  bank_condition_count_differences=dict(zip(ARMS, wrong_counts.tolist())))
    print(json.dumps(report, indent=2))
    if wrong_truth or wrong.any() or wrong_counts.any():
        raise SystemExit(1)


if __name__ == "__main__":
    main()
