"""Independent numerical checks. None of the raw comparison arrays reach the benchmark."""
from benchmark import (bank,check,dump,E,phase,RevisedField,apply,PackedReal,real_phase,
                       BUDGET,audit,unpack,RHO)
from field import ConsolidatingMemory
import numpy as np
from itertools import product
from tempfile import TemporaryDirectory
from pathlib import Path

def require_error(fn):
    try:
        fn()
    except (RuntimeError,ValueError):
        return
    raise AssertionError('validation failed to reject bad input')

def history():
    k = np.zeros((171,64))
    y = np.full((171,32),1+1j)
    theta = np.pi*np.array([-3,-1,1,3])/4
    h = np.sqrt((64-np.sum((theta/1.25)**2))/6)
    pads = np.array([(1,)+a for a in product([-1,1],repeat=5)])[:21]
    for t,p in enumerate(np.vstack((pads,-pads))):
        for j in range(4):
            k[4*t+j,33:37] = np.roll(theta,-j)/1.25
            k[4*t+j,37:43] = p*h
            y[4*t+j] *= 1j**(-j)
    k[168:,43:46] = 8*np.eye(3)
    a = unpack(y)
    b = a.copy()
    b[:168] *= -1
    check(np.unique(k,axis=0).shape[0]==171 and np.unique(phase(k),axis=0).shape[0]==171,'keys')
    return k,a,b

def train(k,v):
    f = RevisedField()
    for key,value in zip(k,v):
        f.write(key,value)
    audit(f,len(v))
    return f

def rel(x,y):
    return float(np.linalg.norm(x-y)/np.linalg.norm(x))

def compare_pair(f,g):
    return dict(old_moment_relative_error=rel(f.moment(),g.moment()),
                revised_patch_relative_difference=rel(f.patch_copy(),g.patch_copy()),
                max_abs_P_difference=float(abs(f.moments()[3]-g.moments()[3]).max()),
                max_abs_D_difference=float(abs(f.moments()[4]-g.moments()[4]).max()))

def collision_tests():
    k,a,b = history()
    A,B = train(k,a),train(k,b)
    d = compare_pair(A,B)
    check(d['old_moment_relative_error']<1e-12 and d['revised_patch_relative_difference']>1e-3,'witness')
    check(abs(d['max_abs_D_difference']-336*np.sqrt(2))<1e-9,'missing D')
    for name,f,v in [('A',A,a),('B',B,b)]:
        scores = f.scores(k)
        d['hits_'+name] = int(np.all((scores>=0)==(v>=0),axis=1).sum())
        d['min_margin_'+name] = float((scores*v).min())
        check(d['hits_'+name]==171,'171-key collision')
    ang = np.zeros((2,64))
    ang[:,33] = np.pi*np.array([1,-3])/4
    ang[:,34] = np.pi*np.array([9,-7])/8
    ang[:,35] = np.sqrt(100-85*np.pi**2/64)
    va = np.ones((2,64))
    f = train(ang/1.25,va)
    ang[:,33] *= -1
    g = train(ang/1.25,va)
    p = compare_pair(f,g)
    check(p['old_moment_relative_error']<1e-12 and abs((f.moments()[3]-g.moments()[3])[33,33]-4j)<1e-9,'P')
    return dict(changed_labels_171=d,changed_keys_2=p)

def operator_tests():
    errors = {k:0. for k in ('G','C','R','P','D','kernel_scores','packed_scores','old_moment','one_cue')}
    def compare(k,x,y):
        errors[k] = max(errors[k],float(abs(x-y).max()))
    loads = (1,32,86,97,119,171,172,194,203,256)
    for i in range(8):
        k,v,q,clean = bank(112530000+i)
        f = RevisedField()
        old = ConsolidatingMemory(memory_size=129,dimension=129,use_hann_window=False,decay=0.)
        old.consolidate()
        packed = PackedReal()
        for j in range(256):
            n = j+1
            f.write(k[j],v[j])
            packed.write(k[j],v[j])
            u = np.r_[phase(k[j]),v[j,:32]+1j*v[j,32:]]
            old.write(u,gain=float(np.vdot(u,u).real))
            if n not in loads:
                continue
            audit(f,n)
            compare('old_moment',old.moment()*old.weight_mass,f.moment()*f.weight_mass)
            z = phase(k[:n]).T
            y = (v[:n,:32]+1j*v[:n,32:]).T
            raw = [z@z.conj().T,y@z.conj().T,y@y.conj().T,z@z.T,y@z.T]
            for name,x,w in zip(('G','C','R','P','D'),f.moments(),raw):
                compare(name,x,w)
            cues = np.vstack((q[:n],clean[:n]))
            scores = f.scores(cues)
            compare('one_cue',scores[0],f.scores(q[0]))
            x = real_phase(k[:n])
            query = real_phase(cues)
            dual = query@x.T@np.linalg.solve(x@x.T+RHO*n/2*np.eye(n),v[:n])
            compare('kernel_scores',scores,dual)
            compare('packed_scores',scores,query@packed.fit().T)
            check(np.array_equal(scores>=0,dual>=0),'independent signs')
    check(max(errors.values())<1e-9,'numeric accuracy')
    return dict(distinct_additional_banks=8,prefixes=list(loads),max_absolute_errors=errors)

def storage_tests():
    k,v,q,_ = bank(122530000)
    obj = RevisedField()
    require_error(lambda:obj.fit())
    require_error(lambda:obj.retrieve(q[0]))
    obj.write(k[0],v[0])
    before = obj.to_bytes()
    for bad in (lambda:obj.write(k[1],np.zeros(64)),lambda:obj.write(np.zeros(64),v[1]),
                lambda:obj.write(np.full(64,np.nan),v[1]),lambda:obj.write(k[1],v[1,:16])):
        require_error(bad)
        check(obj.to_bytes()==before,'non-atomic invalid input')
    require_error(lambda:RevisedField.from_bytes(before[:-1]))
    bad = bytearray(before)
    bad[13:16] = b'\x00\x00\x00'
    require_error(lambda:RevisedField.from_bytes(bad))
    for i in range(1,119):
        obj.write(k[i],v[i])
    with TemporaryDirectory(dir=E) as td:
        p = Path(td)/'resume.wl1'
        obj.save(p)
        check(p.stat().st_size==BUDGET,'raw snapshot')
        restored = RevisedField.load(p)
    for i in range(119,256):
        obj.write(k[i],v[i])
        restored.write(k[i],v[i])
    check(obj.to_bytes()==restored.to_bytes(),'continued state')
    check(np.array_equal(obj.predict(q),restored.predict(q)),'continued scores')
    check(obj._engine is None,'retained engine')
    return dict(bytes=len(obj.to_bytes()),restored_at=119,continued_to=256,identical_bytes=True,
                invalid_writes_unchanged=True,format_and_length_rejected=True,record_lookup_disabled=True,
                arrays=[dict(shape=a.shape,bytes=a.nbytes,owned=a.flags.owndata) for a in (obj._field,obj._control)])

if __name__=='__main__':
    E.mkdir(exist_ok=True)
    out = dict(collision=collision_tests(),operators=operator_tests(),storage=storage_tests())
    dump(E/'validation.json',out)
    print(out)
