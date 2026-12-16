"""Experimental 129-square HME write extension, single aligned site only.

Requires the unmodified HME files at the pinned revision. No per-bank arrays
besides the original field and control. The original module stays untouched.
"""
from pathlib import Path
import hashlib
import os
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
SOURCE = Path(os.environ.get("HME_SOURCE", HERE.parent / "source")).resolve()
PINS = {
    "hme_engine": "080a20056c6c5c88e49c6307845277002ad2091a6a1d7dec66961317bc2c0167",
    "hme_consolidation": "6daa108f59208c88c7b59e119cb66273cc8faa229a816a5f1e624776912340f0",
}
for module, expected in PINS.items():
    src = SOURCE / (module + ".py")
    if not src.is_file() or hashlib.sha256(src.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != expected:
        raise ImportError("Set HME_SOURCE to the pinned checkout at 6bd9f3f. Failed file " + str(src))
sys.path.insert(0, str(SOURCE))
from hme_consolidation import ConsolidatingMemory
for module in PINS:
    if Path(sys.modules[module].__file__).resolve() != (SOURCE/(module+".py")).resolve():
        raise ImportError("Unpinned HME module " + module)

L, F, O = 129, 97, 32
NP = F*(F+1)//2
ND = F*O
BUDGET = L*L*16 + 48
RHO = 10.0**-2.05
OLD_RHO = 10.0**-2.10
TAG = b'WL1'

def phase(key):
    """Return the original phase encoding for one direction or independent rows."""
    x = np.asarray(key)
    if x.ndim not in (1,2) or x.shape[-1]!=64 or np.iscomplexobj(x):
        raise ValueError("Expected real 64-dimensional directions")
    x = x.astype(np.float64,copy=False)
    length = np.linalg.norm(x,axis=-1,keepdims=True)
    if not np.all(np.isfinite(length)) or np.any(length==0):
        raise ValueError("Expected finite nonzero directions")
    z = 8*(x/length)
    mixed = (z+np.roll(z,17,axis=-1))/np.sqrt(2.)
    return np.exp(1.25j*np.concatenate((z,mixed[...,:33]),axis=-1))

def unpack(z):
    return np.concatenate((z.real,z.imag),axis=-1)

def slots():
    r,c = np.tril_indices(L,-1)
    return r[:NP+ND],c[:NP+ND]

def ridge(g,c,penalty):
    return np.linalg.solve(g+penalty*np.eye(g.shape[0]),c.conj().T).conj().T

def apply(coefficients,encoded):
    a,b = coefficients
    return unpack(encoded@a.T+encoded.conj()@b.T)

class RevisedField(ConsolidatingMemory):
    """Pinned research prototype. Its only instance slots are inherited."""
    __slots__ = ()

    def __init__(self):
        super().__init__(dimension=L,memory_size=L,use_hann_window=False,decay=0.)
        self.consolidate()
        self._control['reserved'][0] = tuple(TAG)

    def _validate(self):
        if (not self.consolidated or self._control['reserved'][0].tobytes()!=TAG or
                self._field.shape!=(L,L) or self._field.dtype!=np.complex128 or
                self._control.nbytes+self._field.nbytes!=BUDGET or
                abs(self._field[0,0].imag-self.write_count)>1e-9*max(1,self.write_count)):
            raise ValueError("Invalid or mixed field layout")

    def write(self,key,value):
        """Insert one equal-priority association from a real key and 64 signs."""
        self._validate()
        z = phase(key)
        v = np.asarray(value)
        if (z.ndim!=1 or v.shape!=(64,) or np.iscomplexobj(v) or
                not np.all((v==-1)|(v==1))):
            raise ValueError("Expected one key and 64 real signs")
        y = v[:32]+1j*v[32:]
        u = np.concatenate((z,y))
        p = np.outer(z,z)[np.tril_indices(F)]
        t = np.concatenate((p,np.outer(y,z).ravel()))
        r,c = slots()
        # Translate the aligned Hermitian packing to HME's physical FFT layout.
        add = np.zeros((L,L),dtype=np.complex128)
        add[r,(-c)%L] = 1j*t
        add[c,(-r)%L] = 1j*t.conj()
        add[0,0] = 1j  # anti-Hermitian count marker for detecting mixed writes
        super().write(u,gain=float(np.vdot(u,u).real))
        self._field += add
        self._validate()

    def moments(self):
        """Reconstruct unnormalized G, C, R, P, D using only the retained patch."""
        self._validate()
        if self.write_count==0:
            raise ValueError("Empty field")
        m = self.moment()*self.weight_mass
        r,c = slots()
        t = (self._field[r,(-c)%L]-self._field[c,(-r)%L].conj())/(2j)
        p = np.empty((F,F),dtype=np.complex128)
        i,j = np.tril_indices(F)
        p[i,j] = p[j,i] = t[:NP]
        return m[:F,:F],m[F:,:F],m[F:,F:],p,t[NP:].reshape(O,F)

    def fit(self,rho=RHO):
        """Return temporary widely linear coefficients. No cached parameters."""
        if not np.isfinite(rho) or rho<=0:
            raise ValueError("Expected a positive ridge multiplier")
        g,c,_,p,d = self.moments()
        gram = np.block([[g,p],[p.conj(),g.conj()]])
        w = ridge(gram,np.hstack((c,d)),rho*self.write_count)
        return w[:,:F],w[:,F:]

    def scores(self,query,rho=RHO):
        return apply(self.fit(rho),phase(query))

    def predict(self,query,rho=RHO):
        return np.where(self.scores(query,rho)>=0,1,-1)

    def original_fit(self):
        """Ablation reading the ordinary Hermitian component alone."""
        self._validate()
        m = self.moment()*self.weight_mass
        return ridge(m[:F,:F],m[F:,:F],OLD_RHO*self.write_count)

    def to_bytes(self):
        """Exactly 48 bytes of control followed by the raw little-endian patch."""
        self._validate()
        return self._control.tobytes()+self._field.astype('<c16',copy=False).tobytes()

    @classmethod
    def from_bytes(cls,data):
        if len(data)!=BUDGET:
            raise ValueError("Wrong snapshot length")
        obj = cls()
        raw = np.frombuffer(data,dtype=obj._control.dtype,count=1)
        for name in ('version','memory_size','dimension','hann','reserved','decay'):
            if not np.array_equal(raw[name],obj._control[name]):
                raise ValueError("Wrong field format")
        obj._control[:] = raw
        obj._field[:] = np.frombuffer(data,dtype='<c16',offset=48).reshape(L,L)
        n = obj.write_count
        if (not np.isfinite(obj._field).all() or
                not np.isclose(obj.weight_mass,161*n,rtol=1e-11,atol=1e-10) or
                not np.isclose(raw['squared_mass'][0],161**2*n,rtol=1e-11,atol=1e-10)):
            raise ValueError("Invalid field values or gain")
        obj._validate()
        return obj

    def save(self,path):
        """Exclusive create. Experimental raw WL1 format, no checksum framing."""
        with Path(path).open('xb') as stream:
            stream.write(self.to_bytes())
        return Path(path)

    @classmethod
    def load(cls,path):
        with Path(path).open('rb') as stream:
            return cls.from_bytes(stream.read(BUDGET+1))

    def storage_report(self):
        report = super().storage_report()
        report['consolidated_checkpoint_bytes'] = BUDGET
        return report
