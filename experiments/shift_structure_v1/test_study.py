"""Deterministic checks, independent of any study bank."""
import unittest
import study as st
import numpy as np

class TestShift(unittest.TestCase):
    def setUp(self):
        self.writers = st.source_writers(None)
        a = np.tile(np.arange(1,10),3)
        self.x = st.place(np.stack([np.roll(a,i) for i in range(8)]),np.arange(8))

    def test_identifiability(self):
        r = st.fixture(self.writers)
        self.assertEqual(r["distinct_pooled_states"],1)
        self.assertEqual(r["shift_pairs_per_rule"],289)

    def test_exact_lags(self):
        for t in self.x:
            direct = np.correlate(t,t,"full")[st.D-1:]/st.D
            np.testing.assert_array_equal(self.writers[0](t),direct[st.TOEP])

    def readers(self):
        def compare(key, a, b):
            np.testing.assert_allclose(a,b,atol=1e-10,rtol=0,err_msg=key)
        return st.stores(self.x,self.writers,compare)

    def test_storage(self):
        arrays = (118336+64,2752+64,118336+2944,2944,
                  236672,2752,236672+5888,5888,5888)
        self.assertEqual([r.bytes() for r in self.readers()],[48+x for x in arrays])

    def test_scores(self):
        readers = self.readers()
        for q in (self.x[1], np.sin(np.arange(43)), -self.x[2], np.arange(43)**2):
            scores = [r.scores(q) for r in readers]
            for i in (1,2,3):
                np.testing.assert_allclose(scores[0],scores[i],rtol=0,atol=1e-12)
            for i in (5,6,7):
                np.testing.assert_allclose(scores[4],scores[i],rtol=0,atol=1e-12)
            np.testing.assert_allclose(abs(scores[8]),scores[4],rtol=0,atol=1e-12)

    def test_positive_and_negative(self):
        readers = self.readers()
        for j in (0,16):
            q = st.place(self.x[3,3:30][None,:],np.array([j]))[0]
            for reader in readers[4:]:
                self.assertEqual(reader.query(q),(3,j-3))

    def test_tie_order(self):
        readers = self.readers()
        for r in readers[:4]:
            self.assertEqual(r.pick(np.ones(8)),(0,0))
        for r in readers[4:]:
            self.assertEqual(r.pick(np.ones((8,33))),(0,-16))

if __name__=="__main__":
    unittest.main()
