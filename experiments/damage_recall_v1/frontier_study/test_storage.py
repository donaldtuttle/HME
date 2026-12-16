"""Tests for the outer storage format and the incremental-to-batch path."""
import unittest
from sweep import np,d,pack,data,field,equations,solve,original_mask
from coded import wrap,unwrap,ec
from check_field import ConsolidatingMemory,TAG,write

class StorageTests(unittest.TestCase):
    def test_counter_and_control(self):
        hdr,code=wrap(bytes(16*ec.K),172)
        self.assertEqual(len(hdr)+code.nbytes,266304)
        for bit in range(8*len(hdr)):
            copy=bytearray(hdr)
            copy[bit//8]^=1<<(bit%8)
            with self.assertRaises(ValueError):
                unwrap(copy,code)

    def test_zero_and_occupied_masks(self):
        crowded=np.zeros((ec.K,2),dtype='<u8')
        crowded[:,0]=np.arange(1,ec.K+1)
        for data_in in [bytes(16*ec.K),crowded.tobytes()]:
            hdr,code=wrap(data_in,172)
            self.assertFalse(np.any((code.view('u1').reshape(-1,16)==0).all(1)))
            ix=np.random.default_rng(87043).permutation(ec.N)[:ec.P+1]
            code.view('u1').reshape(-1,16)[ix[:-1]]=0
            payload,n,found=unwrap(hdr,code)
            self.assertEqual(n,172)
            self.assertTrue(np.array_equal(found,np.sort(ix[:-1])))
            self.assertTrue(payload.tobytes()==data_in)
            code.view('u1').reshape(-1,16)[ix[-1]]=0
            with self.assertRaises(ValueError):
                unwrap(hdr,code)

    def test_ordinary_and_damaged_incremental(self):
        for j in (0,1):
            k,v,q,_=d.bank(7750000+j)
            X,_,Q,Z,Y=data(7750000+j)
            f=ConsolidatingMemory(dimension=129,memory_size=129,use_hann_window=False,decay=0.)
            f.consolidate()
            f._control['reserved'][0]=tuple(TAG)
            for i in range(172):
                write(f,k[i],v[i])
                n=i+1
                if n not in (64,172): continue
                patch=f.patch_copy()
                batch=field(Z[:n],Y[:n])
                self.assertLess(np.max(abs(patch-batch)),1e-9)
                order=original_mask(7760000,j,n,batch.size)
                for loss in (0,1,5):
                    results=[]
                    for a in (patch,batch):
                        state=a.copy()
                        state.flat[order[:round(state.size*loss/100)]]=0
                        results.append(solve(equations(state,'field',n,Q[:n]),v[:n]))
                    self.assertTrue(np.array_equal(*results))
                    if loss==0:
                        raw=pack(X[:n],v[:n])
                        self.assertTrue(np.array_equal(results[0],solve(equations(raw,'packed',n,Q[:n]),v[:n])))

if __name__=='__main__':
    unittest.main()
