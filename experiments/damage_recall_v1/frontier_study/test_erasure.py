"""Independent parity oracle and known-erasure tests. Run from this directory."""
import unittest
import numpy as np
from erasure import K, P, N, encode, recover


def gf_multiply(a, b):
    """Polynomial multiplication by shifts and XOR, independent of C log tables."""
    a, b = np.broadcast_arrays(np.asarray(a, dtype=np.uint32),
                               np.asarray(b, dtype=np.uint32))
    out = np.zeros_like(a)
    for _ in range(16):
        out ^= a * (b & 1)
        b = b >> 1
        a = (a << 1) ^ ((a >> 15) * 0x1100B)
    return out


def gf_inverse(a):
    """Fermat inversion by squaring. The target exponent is 65534."""
    power = np.array(a, dtype=np.uint32)
    value = np.ones_like(power)
    for _ in range(15):
        power = gf_multiply(power, power)
        value = gf_multiply(value, power)
    if not np.all(gf_multiply(value, a) == 1):
        raise ArithmeticError("Noninvertible denominator")
    return value


def oracle_parity(payload, i):
    values = np.frombuffer(payload, dtype='<u2').reshape(K, 8)
    scale = gf_inverse(i ^ np.arange(K, dtype=np.uint32))
    contributions = gf_multiply(values, scale[:, None])
    return np.bitwise_xor.reduce(contributions, axis=0).astype('<u2').tobytes()


class ErasureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rng = np.random.default_rng(43207)
        block = np.frombuffer(rng.bytes(16*K), dtype='<u8').copy()
        # Include zero cells, signed zero, infinities and NaN payloads.
        block[:8] = [0, 0, 1 << 63, 0x7ff0000000000000, 0x7ff5000000000001,
                     0x7ff8000000000003, 0xffffffffffffffff, 0]
        cls.data = block.tobytes()
        cls.code = encode(cls.data)

    def test_budget_and_systematic_prefix(self):
        self.assertEqual(self.code.shape, (16641,))
        self.assertEqual(self.code.dtype, np.complex128)
        self.assertEqual(self.code.nbytes + 48, 266304)
        self.assertEqual(self.code[:K].tobytes(), self.data)
        self.assertEqual(recover(self.code, []).tobytes(), self.data)

    def test_independent_polynomial_parity(self):
        for i in (K, K+P//2, N-1):
            with self.subTest(coordinate=i):
                self.assertEqual(self.code[i:i+1].tobytes(), oracle_parity(self.data, i))

    def test_zero_payload(self):
        self.assertEqual(encode(bytes(16*K)).tobytes(), bytes(16*N))

    def check_pattern(self, erased):
        # Replace cells with arbitrary bytes, including nonzero garbage.
        damaged = self.code.copy()
        damaged.view(np.uint8).reshape(-1, 16)[erased] = 0xa5
        before = damaged.tobytes()
        decoded = recover(damaged, erased)
        self.assertEqual(decoded.shape, (K,))
        self.assertEqual(decoded.dtype, np.complex128)
        self.assertTrue(decoded.tobytes() == self.data)
        self.assertTrue(damaged.tobytes() == before)

    def test_exact_limit(self):
        for missing_payload in (0, 1, P//2, P-1, P):
            with self.subTest(missing_payload=missing_payload):
                # Erase first data positions and first parity positions.
                # Reconstruction must use the last surviving parity rows.
                idx = np.r_[np.arange(missing_payload), np.arange(K,K+P-missing_payload)]
                self.assertEqual(idx.size, P)
                self.check_pattern(idx)

    def test_random(self):
        for seed in (13001, 13002, 13003):
            order = np.random.default_rng(seed).permutation(N)
            for m in (round(N/100), round(5*N/100), P):
                with self.subTest(seed=seed,count=m):
                    self.check_pattern(order[:m])

    def test_invalid(self):
        for ix in (np.arange(P+1), [-1], [N], [3, 3], [3.0], [[1]], [True]):
            with self.assertRaises(ValueError):
                recover(self.code, ix)
        with self.assertRaises(ValueError):
            encode(self.code)
        with self.assertRaises(ValueError):
            recover(self.code[:K], [])

    def test_unknown_corruption_outside_model(self):
        changed = self.code.copy()
        changed[10] = 0
        self.assertFalse(recover(changed, []).tobytes() == self.data)
        self.assertTrue(recover(changed, [10]).tobytes() == self.data)


if __name__ == '__main__':
    unittest.main()
