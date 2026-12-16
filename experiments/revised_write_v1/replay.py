"""Read an actual 266,304-byte snapshot with only NumPy. Fit before generating cues."""
import os
for env in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[env]='1'
from pathlib import Path
import struct
import sys
import numpy as np

ROOT = Path(__file__).resolve().parent
FILE = ROOT/'evidence'/'bank-102530000.wl1'

def read_coefficients(data):
    if len(data)!=266304:
        raise ValueError('Wrong byte count')
    ver,side,d,hann,tag,decay,mass,mass2,n = struct.unpack_from('<IIIB3sdddQ',data)
    if (ver,side,d,hann,tag,decay)!=(2,129,129,0,b'WL1',0.) or n!=171:
        raise ValueError('Expected the 171-write WL1 demo')
    raw = np.frombuffer(data,dtype='<c16',offset=48).reshape(129,129)
    F = raw[:,(-np.arange(129))%129]
    H = (F+F.conj().T)/2
    S = (F-F.conj().T)/(2j)
    if not np.isclose(S[0,0],n) or not np.isclose(mass,n*161) or not np.isclose(mass2,n*161**2):
        raise ValueError('Invalid counts')
    vals = S[np.tril_indices(129,k=-1)]
    G,C = H[:97,:97],H[97:,:97]
    D = vals[4753:7857].reshape(32,97)
    P = np.zeros_like(G)
    P[np.tril_indices(97)] = vals[:4753]
    P += np.tril(P,-1).T
    # Convert to real coordinates independently of the complex benchmark solve.
    gram = np.block([[(G+P).real,(P-G).imag],[(P+G).imag,(G-P).real]])/2
    cross = np.block([[(C+D).real,(D-C).imag],[(C+D).imag,(C-D).real]])/2
    return np.linalg.solve(gram+(n*10.**-2.05/2)*np.eye(194),cross.T).T

def make_demo():
    from benchmark import bank,RevisedField
    k,v,_,_ = bank(102530000)
    obj = RevisedField()
    for i in range(171):
        obj.write(k[i],v[i])
    FILE.write_bytes(obj.to_bytes())

def evaluate():
    # No keys, labels, seed or evidence are supplied to the fit.
    W = read_coefficients(FILE.read_bytes())
    rng = np.random.default_rng(102530000)
    x = rng.normal(size=(256,64))
    x /= np.linalg.norm(x,axis=1,keepdims=True)
    labels = rng.integers(2,size=(256,64)).astype(bool)
    noisy = x+rng.normal(scale=.0125,size=x.shape)
    for j,q in enumerate([noisy,x]):
        d = q[:171]/np.linalg.norm(q[:171],axis=1,keepdims=True)
        theta = 10*np.hstack([d,(d+np.roll(d,17,axis=1))[:,:33]/np.sqrt(2)])
        predictions = np.hstack([np.cos(theta),np.sin(theta)])@W.T
        hits = ((predictions>=0)==labels[:171]).all(1)
        print(('Noisy' if j==0 else 'Clean'),int(hits.sum()),'of 171 words in this one example bank')
        audit = ROOT/'evidence'/'fresh.npz'
        if audit.exists():
            with np.load(audit) as z:
                saved = z['decisions'][0,0,j,171-32,:22]
            if not np.array_equal(saved,np.packbits(hits)):
                raise ValueError('Example does not match the benchmark')
    print('Fit used only the',FILE.stat().st_size,'bytes in',FILE.name)

if __name__=='__main__':
    if '--build' in sys.argv:
        make_demo()
    evaluate()
