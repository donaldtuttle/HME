"""Research-only AF1 byte reload and count checks on the four original pilot banks.

Run next to the unpacked frontier_study, center_check and damage_dev directories.
Uses the same HME_SOURCE and WL1_DIR as check_field.py. This checks intact
snapshots and isolated faults. It neither repairs damage nor authenticates data.
"""
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'frontier_study'))
from check_field import ConsolidatingMemory, affine, check_state, d, np, write

HEADER = struct.Struct('<IIIB3sdddQ')
SIZE = 48 + 129 * 129 * 16


def new_field():
    f = ConsolidatingMemory(memory_size=129, dimension=129, use_hann_window=False, decay=0.)
    f.consolidate()
    f._control['reserved'][0] = tuple(b'AF1')
    return f


def dump(f):
    check_state(f, f.write_count)
    return f._control.tobytes() + f._field.astype('<c16', copy=False).tobytes(order='C')


def reload_af1(blob):
    """Decode a nonempty AF1 snapshot using its bytes alone, including the count."""
    if len(blob) != SIZE:
        raise ValueError('invalid snapshot length')
    version, size, dim, hann, tag, decay, mass, squared, n = HEADER.unpack_from(blob)
    if (version, size, dim, hann, tag, decay) != (2, 129, 129, 0, b'AF1', 0.):
        raise ValueError('invalid AF1 layout')
    p = np.frombuffer(blob, dtype='<c16', offset=HEADER.size).reshape(129, 129)
    if not np.isfinite(p).all() or not np.isfinite([mass, squared]).all():
        raise ValueError('nonfinite data')
    if n == 0 or abs(p[0, 0].imag - n) > 1e-8:
        raise ValueError('invalid count marker')
    # Reversing the physical columns exposes the aligned diagonal. Each target
    # is a complex pair of unit signs, so every target diagonal must be 2*n.
    rows = np.arange(129)
    diag = p[rows, (-rows) % 129].real
    if not np.allclose(diag[97:], 2*n, rtol=0, atol=1e-8):
        raise ValueError('invalid target count')
    # Centered features have variable gain. The diagonal sum equals total gain.
    if (mass <= 0 or not np.isclose(diag.sum(), mass, rtol=1e-11, atol=1e-8)
            or squared < (1-1e-11)*mass**2/n or squared > (1+1e-11)*mass**2):
        raise ValueError('inconsistent gain moments')
    f = new_field()
    f._control[:] = np.frombuffer(blob, dtype=f._control.dtype, count=1)
    f._field[:] = p
    check_state(f, n)
    return f


class TestReload(unittest.TestCase):
    def test_round_trips_and_continuation(self):
        comparisons = 0
        for seed in range(7500000, 7500004):
            keys, values, queries, _ = d.bank(seed)
            original = new_field()
            for i in range(172):
                write(original, keys[i], values[i])
                if i >= 64:
                    write(resumed, keys[i], values[i])
                if i+1 not in (64, 172):
                    continue
                n = i+1
                raw = dump(original)
                self.assertEqual(len(raw), 266304)
                if n == 172:
                    self.assertEqual(dump(resumed), raw)
                loaded = reload_af1(raw)
                self.assertEqual(loaded.write_count, n)
                self.assertEqual(dump(loaded), raw)
                expected = affine(original, queries[:n])
                actual = affine(loaded, queries[:n])
                for x, y in zip(expected, actual):
                    np.testing.assert_array_equal(x, y)
                comparisons += n * 64
                for bit in range(64):
                    bad = bytearray(raw)
                    bad[40+bit//8] ^= 1 << (bit % 8)
                    with self.assertRaisesRegex(ValueError, 'count marker'):
                        reload_af1(bad)
                if n == 64:
                    resumed = loaded
        print(f'8 snapshots, {comparisons} scores identical, 4 resumed streams, '
              '512 of 512 count-only bit flips rejected. No ledger.')

    def test_invalid_snapshot(self):
        k, v, _, _ = d.bank(7500000)
        f = new_field()
        write(f, k[0], v[0])
        raw = dump(f)
        for bad in (raw[:-1], raw+b'x', raw[:13]+b'WL1'+raw[16:]):
            with self.assertRaises(ValueError):
                reload_af1(bad)
        for offset, value in [(24, 0.), (32, -1.), (56, 0.), (80, float('nan'))]:
            bad = bytearray(raw)
            struct.pack_into('<d', bad, offset, value)
            with self.assertRaises(ValueError):
                reload_af1(bad)
        # If count and marker both changed, an intact output diagonal detects it.
        bad = bytearray(raw)
        struct.pack_into('<Q', bad, 40, 2)
        struct.pack_into('<d', bad, 56, 2.)
        with self.assertRaisesRegex(ValueError, 'target count'):
            reload_af1(bad)


if __name__ == '__main__':
    unittest.main(verbosity=2)
