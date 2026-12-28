"""Step 1: write nine waveforms into three HME fields and save them to plates.json.
Run tools/measure.js afterwards to fill in the recovery table. Needs numpy and HME 3.1.0."""
import base64, json
from pathlib import Path
import numpy as np
from hme_engine import HMEEngine, HMEConfig
N=64; S=192; t=np.arange(N)/N; TAU=2*np.pi
def bl(a,b=None,H=24):
    k=np.arange(1,H+1); w=np.sinc(k/(H+1))
    x=sum(w[i]*a(n)*np.sin(TAU*n*t) for i,n in enumerate(k))
    if b: x=x+sum(w[i]*b(n)*np.cos(TAU*n*t) for i,n in enumerate(k))
    return x
form=lambda n,F:sum(g*np.exp(-((n-c)/w)**2) for c,w,g in F)
W=[("Saw",bl(lambda n:1/n)),("Square",bl(lambda n:(n%2)/n)),
("Thin pulse",bl(lambda n:np.sin(TAU*.12*n)/n,lambda n:(1-np.cos(TAU*.12*n))/n)),
("Triangle",bl(lambda n:(n%2)*(-1)**((n-1)//2)/n**2)),
("FM bell",np.sin(TAU*t+2.6*np.sin(TAU*5*t))),("FM growl",np.sin(TAU*t+3.4*np.sin(TAU*2*t+.6))),
("Hard sync",(lambda x:x-x.mean())(bl(lambda n:np.sinc((n-3.6)/1.5)/1.0+.25/n,lambda n:.4*np.sinc((n-3.6)/2)))),
("Vowel ah",bl(lambda n:form(n,[(6,2,1),(10,2,.7),(1,1,.5)]))),
("Organ",bl(lambda n:{1:1,2:.8,3:.6,4:.5,6:.35,8:.4}.get(n,0)))]
V=[(n,(x-x.mean())/np.linalg.norm(x-x.mean())) for n,x in W]
sim=lambda a,b:abs(a@b)/(np.linalg.norm(a)*np.linalg.norm(b)+1e-30)
out={"N":N,"S":S,"names":[n for n,_ in V],"plates":[]}
for name,sp in [("Roomy",64),("Overlapping",40),("Crammed",24)]:
    e=HMEEngine(hme_config=HMEConfig(memory_size=S,encoding_resolution=N,use_hann_window=False))
    pos=[]
    for i,(n,v) in enumerate(V):
        p=(96+(i//3-1)*sp,96+(i%3-1)*sp); pos.append(p); e.encode_memory(v,p,strength=1.0,tag=n)
    F=e.hme.field
    if sp==64:
        err=max(np.abs(e.hme._generate_pattern(v)[1]-np.outer(v,v[(-np.arange(N))%N])).max() for _,v in V)
        print("max |pattern - v⊗reversed(v)|",err,"max imag",np.abs(F.imag).max())
        base=max(sim(a[1],b[1]) for i,a in enumerate(V) for b in V[:i]); print("max pair sim",base)
    f=F.real
    m=np.abs(f).max(); q=np.round(f/m*32767).astype('<i2')
    out["plates"].append({"name":name,"pos":pos,"mean_match":[],"f":base64.b64encode(q.tobytes()).decode()})
out["v"]=[np.round(v,5).tolist() for _,v in V]
j=lambda x:json.dumps(x,separators=(",",":"))
(Path(__file__).resolve().parent.parent/"plates.json").open("w").write("[\n"+",\n".join([j({"names":out["names"],"v":out["v"]})]+[j(p) for p in out["plates"]])+"\n]\n")
