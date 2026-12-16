"""Load the earlier pilot and the pinned WL1 benchmark. No source file edits."""
import os, sys, csv
from pathlib import Path
HERE=Path(__file__).resolve().parent
PILOT=Path(os.getenv('DAMAGE_DIR',HERE.parent/'damage_dev')).resolve()
sys.path.insert(0,str(PILOT))
import damage as d
import numpy as np

def sphere_mean():
    # U is uniform on S^63. Expand E[cos(10 U_1)] using the even moments.
    from math import fsum
    terms=[1.0]
    for k in range(1,40):
        terms.append(terms[-1]*(-25.0)/(k*(31+k)))
    return fsum(terms)

MUS={'raw':0.,'gaussian':float(np.exp(-1.25**2/2)),'sphere':sphere_mean()}

def inc(z, v):
    y=v[:32]+1j*v[32:]
    u=np.r_[z,y]
    f=np.outer(u,u.conj())
    t=np.r_[np.outer(z,z)[d.II,d.JJ],np.outer(y,z).ravel()]
    f[d.R,d.C]+=1j*t
    f[d.C,d.R]+=1j*t.conj()
    f[0,0]+=1j
    return f[:,d.REV].copy()

def save(name,header,rows):
    with (HERE/name).open('w',newline='') as stream:
        writer=csv.writer(stream,lineterminator='\n')
        writer.writerow(header.split())
        writer.writerows(rows)

def bootstrap(rng,obs):
    # First axis indexes banks. Apply each resample to every paired column.
    n=len(obs)
    parts=[]
    for _ in range(100):
        idx=rng.integers(n,size=(100,n))
        parts.append(obs[idx].mean(axis=1))
    return np.percentile(np.concatenate(parts,axis=0),[2.5,97.5],axis=0)
