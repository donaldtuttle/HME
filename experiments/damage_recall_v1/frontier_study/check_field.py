"""Check a centered affine field against batched complex and packed-real references.

This private intact-state check calls the pinned HME FFT adapter for each ordinary
moment write. It uses direct indexing for WL1's complementary terms and 129 new
complex degrees of freedom. The raw test layout is distinct from released WL1.
Run with python -B check_field.py. Set HME_SOURCE and WL1_DIR as for damage.py.
"""
from pathlib import Path
import csv
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "center_check"))
from common import d, MUS, np
from hme_consolidation import ConsolidatingMemory
from field import phase, ridge, unpack

MU = MUS["sphere"]
RHO = .01
TRIL = np.tril_indices(97)
TRIU = np.triu_indices(194)
ALL_R, ALL_C = np.tril_indices(129, -1)
BASE = 97 * 98 // 2 + 32 * 97
END = BASE + 129
R, C = ALL_R[:END], ALL_C[:END]
COL = (-np.arange(129)) % 129
TAG = b"AF1"


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def check_close(a, b, label, limit=1e-9):
    delta = float(np.max(np.abs(a - b)))
    require(delta < limit, (label, delta))
    return delta


def write(field, key, value):
    z = phase(key) - MU
    y = value[:32] + 1j * value[32:]
    u = np.r_[z, y]
    # Centering changes the gain on every write. Keep only the adapter's
    # existing mass and squared mass. The count stays in the original header.
    field.write(u, gain=float(np.vdot(u, u).real))
    terms = np.r_[np.outer(z, z)[TRIL], np.outer(y, z).ravel(), u]
    field._field[R, COL[C]] += 1j * terms
    field._field[C, COL[R]] += 1j * terms.conj()
    field._field[0, 0] += 1j


def check_state(field, n):
    info = field.storage_report()
    require(field.consolidated and field._engine is None and not hasattr(field, '__dict__'),
            'extra retained state')
    require(field._field.flags.owndata and field._control.flags.owndata, 'array views')
    require(field.write_count == n and abs(field._field[0, 0].imag - n) < 1e-9, 'count')
    require(field._control['reserved'][0].tobytes() == TAG, 'unexpected tag')
    require((info['field_bytes'], info['control_bytes'], info['retained_array_bytes'])
            == (266256, 48, 266304), 'numeric budget')
    require(all(info[k] == 0 for k in ('records', 'payloads', 'patterns', 'lineage_nodes',
                                       'lineage_edges')), 'ledger')
    return info


def affine(field, queries):
    """Widely linear numerical solve using only the stored field and its control."""
    n = field.write_count
    h = field.moment() * field.weight_mass
    a = field.patch_copy()[:, COL]
    coeff = ((a - a.conj().T) / (2j))[R, C]
    split = 97 * 98 // 2
    p = np.empty((97, 97), complex)
    p[TRIL] = p.T[TRIL] = coeff[:split]
    yz = coeff[split:BASE].reshape(32, 97)
    s, t = coeff[BASE:BASE+97], coeff[BASE+97:]
    gram = h[:97, :97] - np.outer(s, s.conj()) / n
    cross = h[97:, :97] - np.outer(t, s.conj()) / n
    p -= np.outer(s, s) / n
    yz -= np.outer(t, s) / n
    aug = np.block([[gram, p], [p.conj(), gram.conj()]])
    w = ridge(aug, np.hstack((cross, yz)), RHO * n)
    zq = phase(queries) - MU - s / n
    pred = np.hstack((zq, zq.conj())) @ w.T + t / n
    return unpack(pred), unpack(s), unpack(t)


def batched_patch(x, values):
    """Independent algebraic reconstruction with cos/sin inputs and complex matrix products."""
    z = x[:, :97] + 1j * x[:, 97:]
    y = values[:, :32] + 1j * values[:, 32:]
    u = np.hstack((z, y))
    anti = np.zeros((129, 129), complex)
    anti[R, C] = np.r_[(z.T @ z)[TRIL], (y.T @ z).ravel(), u.sum(axis=0)]
    anti += anti.conj().T
    anti[0, 0] = len(u)
    patch = u.T @ u.conj() + 1j * anti
    gains = (np.abs(u)**2).sum(axis=1)
    return patch[:, COL], gains


def reference(x, values, q):
    """Read all solver inputs from the 15,795 packed cells plus count."""
    n = np.uint64(len(x))
    flat = np.concatenate(((x.T @ x)[TRIU], (values.T @ x).ravel(),
                           x.sum(axis=0), values.sum(axis=0), [0.]))
    require(flat.nbytes + n.nbytes == 252728, 'packed layout')
    n = int(n)
    g = np.empty((194, 194))
    g[TRIU] = g.T[TRIU] = flat[:18915]
    c = flat[18915:31331].reshape(64, 194)
    s, t = flat[31331:31525], flat[31525:31589]
    raw_g, raw_c = g.copy(), c.copy()
    g -= np.outer(s, s) / n
    c -= np.outer(t, s) / n
    g.flat[::195] += RHO * n / 2
    pred = (q - s / n) @ np.linalg.solve(g, c.T) + t / n
    return pred, raw_g, raw_c, s, t


def trial(seed):
    keys, v, q, _ = d.bank(seed)
    field = ConsolidatingMemory(dimension=129, memory_size=129, use_hann_window=False, decay=0.)
    field.consolidate()
    field._control['reserved'][0] = tuple(TAG)
    for i in range(172):
        write(field, keys[i], v[i])
        n = i + 1
        info = check_state(field, n)
        if n not in (64, 172):
            continue
        scores, s, t = affine(field, q[:n])
        # No retained serialization buffer. Length excludes Python/allocator overhead.
        raw_size = len(field._control.tobytes()) + len(field._field.astype('<c16', copy=False).tobytes())
        require(raw_size == 266304, 'raw numeric snapshot')
        x, query = d.real_phase(keys[:n]), d.real_phase(q[:n])
        x[:, :97] -= MU
        query[:, :97] -= MU
        expected_patch, gains = batched_patch(x, v[:n])
        max_patch = check_close(field.patch_copy(), expected_patch, 'physical FFT layout')
        check_close(field.weight_mass, gains.sum(), 'mass')
        check_close(field._control['squared_mass'][0], gains @ gains, 'squared mass', 1e-7)
        expected, g, c, sx, tv = reference(x, v[:n], query)
        fg, fc = d.read(field.patch_copy(), 'direct', 0)
        max_stat = max(check_close(a, b, name) for a, b, name in
                       [(fg, g, 'Gram'), (fc, c, 'cross'), (s, sx, 'sum x'), (t, tv, 'sum v')])
        max_score = check_close(scores, expected, 'scores')
        require(np.array_equal(scores >= 0, expected >= 0), 'predicted sign mismatch')
        hits = np.all((scores >= 0) == (v[:n] > 0), axis=1).sum()
        yield [seed, n, info['field_bytes'], info['control_bytes'], raw_size, info['records'],
               max_patch, max_stat, max_score, int(hits)]


def main():
    require(len(ALL_R) - BASE == 399 and len(ALL_R) - END == 270, 'slot count')
    require(np.array_equal(R[:BASE], d.R) and np.array_equal(C[:BASE], d.C), 'WL1 order')
    rows = [row for seed in range(7500000, 7500004) for row in trial(seed)]
    require(len(rows) == 8, 'missing check')
    with (HERE / 'field_checks.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow('seed writes patch_bytes header_bytes raw_bytes records max_patch_error '
                        'max_stat_error max_score_error whole_hits'.split())
        writer.writerows(rows)
    print('8 intact checks passed. Largest absolute patch, statistic and score errors:',
          *(max(row[i] for row in rows) for i in (6, 7, 8)))


if __name__ == '__main__':
    main()
