"""Fixed encodings and random paired data for the matched feature study."""

import os

for variable in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
                 "VECLIB_MAXIMUM_THREADS"):
    os.environ[variable] = "1"

import csv
import hashlib
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SOURCE = "6bd9f3f8637cd147513417c28ae089ace5be329b"
MODELS = ("hme97", "real97", "real201", "phase194", "real194")
BYTES = dict(zip(MODELS, (266304, 87696, 265328, 250656, 250656)))
LOADS = np.arange(32, 257)
TUNE_SEED, TEST_SEED = 72530000, 82530000


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_rows(path, rows):
    with path.open("w", encoding="utf-8", newline="") as out:
        w = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


def data(seed):
    rng = np.random.default_rng(seed)
    x = unit(rng.normal(size=(256, 64)))
    v = 2.0 * rng.integers(2, size=(256, 64)) - 1.0
    noisy = unit(x + rng.normal(scale=0.0125, size=x.shape))
    return 8*x, v, 16*x, 16*noisy


def encode(x, model):
    z = 8*unit(x)
    if model in ("hme97", "phase194"):
        extra = (z + np.roll(z, 17, axis=-1)) / np.sqrt(2.0)
        h = np.concatenate((z, extra[..., :33]), axis=-1)
        phase = np.exp(1.25j*h)
        if model == "hme97":
            return phase
        return np.concatenate((phase.real, phase.imag), axis=-1)
    require(model in MODELS, "unknown configuration")
    products = [z*np.roll(z, lag, axis=-1) for lag in (17, 29, 1)]
    return np.concatenate([z] + products, axis=-1)[..., :int(model[4:])]


def pack(v):
    return v[..., :32] + 1j*v[..., 32:]
