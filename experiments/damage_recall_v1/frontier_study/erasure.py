"""Fixed 15795 + 846 Cauchy MDS erasure control over 16-byte cells.

Builds the accompanying erasure.c at import using GCC on Linux. Input and
output complex128 arrays are byte containers. Never operate on parity with
floating-point arithmetic. The 48 protected header bytes are external.
"""
import ctypes as ct
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

K, P = 15795, 846
N = K + P
HERE = Path(__file__).resolve().parent


def _load():
    with TemporaryDirectory(prefix=".build-cauchy-", dir=HERE) as temp:
        lib = Path(temp) / "cauchy.so"
        subprocess.run(["gcc", "-std=c11", "-O3", "-shared", "-fPIC",
                        str(HERE / "erasure.c"), "-o", str(lib)], check=True)
        dll = ct.CDLL(str(lib))
        dll.cauchy_init.argtypes = []
        dll.cauchy_encode.argtypes = [ct.c_void_p]
        dll.cauchy_recover.argtypes = [ct.c_void_p] * 3
        if dll.cauchy_init() != 0:
            raise ArithmeticError("GF(2^16) generator period check failed")
        return dll


_LIB = _load()


def _cells(obj, count):
    if isinstance(obj, (bytes, bytearray, memoryview)):
        data = np.frombuffer(obj, dtype=np.uint8)
    else:
        a = np.asarray(obj)
        if a.dtype.hasobject:
            raise TypeError("Provide fixed-width numeric or byte data")
        data = np.ascontiguousarray(a).view(np.uint8).reshape(-1)
    if data.nbytes != 16 * count:
        raise ValueError(f"Expected exactly {count} 16-byte cells")
    return data


def encode(payload):
    """Encode K payload cells. Return a new flat complex128 array of N cells."""
    data = _cells(payload, K)
    coded = np.empty(N, dtype=np.complex128)
    coded.view(np.uint8)[:16*K] = data
    if _LIB.cauchy_encode(coded.ctypes.data):
        raise MemoryError("Cauchy encoding failed")
    return coded


def recover(damaged, indices):
    """Recover K payload cells from N cells and the known erasure indices.

    The index list is external side information. No other cells are checked.
    Unknown corruptions and incorrect index lists may give silent errors.
    """
    src = _cells(damaged, N)
    ix = np.asarray(indices)
    if ix.ndim != 1 or (ix.size and ix.dtype.kind not in 'iu'):
        raise ValueError("Expected a one-dimensional integer index list")
    if ix.size > P or (ix.size and (ix.min() < 0 or ix.max() >= N)):
        raise ValueError("Out-of-range erasure or more than 846 missing cells")
    bad = np.zeros(N, dtype=np.uint8)
    bad[ix.astype(np.intp)] = 1
    if bad.sum() != ix.size:
        raise ValueError("Erasure list contains duplicate positions")
    data = np.empty(K, dtype=np.complex128)
    status = _LIB.cauchy_recover(src.ctypes.data, bad.ctypes.data, data.ctypes.data)
    if status == -2:
        raise MemoryError("Cauchy decoding failed")
    if status:
        raise ValueError("Unrecoverable erasure pattern")
    return data
