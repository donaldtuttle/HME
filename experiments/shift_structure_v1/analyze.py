"""Rebuild the pre-specified accuracy, timing and decision tables from raw observations."""
from study import ARMS, B, T, SIG, FAMILY, N, check, freeze, write_csv, dump, sha
from pathlib import Path
import argparse
import csv
import json
import numpy as np

MATCH = {0:1, 2:3, 4:5, 6:7}
CONTROLS = (1, 3, 5, 7, 8)

def ci(draws):
    return np.percentile(draws,[2.5,97.5],axis=0)

def measure(path):
    freeze()
    checks = json.loads((path/"checks.json").read_text())
    check(checks["valid"], "equivalence checks failed")
    with (path/"storage.csv").open() as f:
        storage = [int(x["total_bytes"]) for x in csv.DictReader(f)]
    with np.load(path/"decisions.npz") as data:
        p, truth = data["pred"], data["truth"]
    eq = p == truth[:,:,None,None,:,:]
    correct = np.concatenate((eq,eq.all(-1,keepdims=True)),axis=-1)
    counts = correct.sum(axis=-2)
    columns = ("identity","shift","joint")
    with (path/"counts.csv").open() as f:
        recorded = list(csv.DictReader(f))
    check(len(recorded)==np.prod(counts.shape[:-1]), "count rows")
    for r in recorded:
        ind = (FAMILY.index(r["family"]),int(r["bank"]),SIG.index(float(r["sigma"])),ARMS.index(r["arm"]))
        check(np.array_equal(counts[ind],[int(r[k]) for k in columns]),"per-bank discrepancy")
    g = np.random.default_rng(163202613)
    boot = g.integers(B,size=(10000,B))
    # Bootstrap means via bank multiplicities, retaining cross-method pairing.
    weights = np.stack([np.bincount(i,minlength=B) for i in boot]).astype(float)/B
    accrows, contrasts, prim = [],[],{}
    for f,family in enumerate(FAMILY):
        for s,sigma in enumerate(SIG):
            for e,metric in enumerate(columns):
                c = counts[f,:,s,:,e]
                rates = c.mean(0)/N
                draws = weights @ (c/N)
                lo, hi = ci(draws)
                best = min(CONTROLS,key=lambda i:(-rates[i],storage[i],ARMS[i]))
                for a,name in enumerate(ARMS):
                    accrows.append(dict(family=family, sigma=sigma, metric=metric, arm=name,
                                        hits=c[:,a].sum(), n=B*N, percent=rates[a]*100,
                                        lo95=lo[a]*100, hi95=hi[a]*100))
                for a,k in MATCH.items():
                    for j in sorted({k,best}):
                        left,right=ci(draws[:,a]-draws[:,j])
                        contrasts.append(dict(family=family,sigma=sigma,metric=metric,
                            field=ARMS[a],control=ARMS[j],matched=(j==k),best=(j==best),
                            gap_pp=(rates[a]-rates[j])*100,lo95_pp=left*100,hi95_pp=right*100))
                if f==0 and s==1 and e!=1:
                    prim[metric] = (rates,draws,best)
    write_csv(path/"accuracy.csv",accrows)
    write_csv(path/"contrasts.csv",contrasts)
    with np.load(path/"timing.npz") as data:
        ns, order = data["ns"], data["order"]
    check(ns.shape == (T,3,len(ARMS),N) and (ns>0).all(), "timer shape or resolution")
    check((np.sort(order,axis=-1)==np.arange(len(ARMS))).all(),"timing order")
    bank_med = np.median(ns,axis=(1,3))
    bidx = np.random.default_rng(163202615).integers(T,size=(10000,T))
    cost, ratios = [],{}
    for i,name in enumerate(ARMS):
        flat = ns[:,:,i,:].ravel()/1000
        cost.append(dict(arm=name,bytes=storage[i],calls=len(flat),median_us=np.median(flat),
                         p95_us=np.percentile(flat,95),median_of_bank_medians_us=np.median(bank_med[:,i])/1000))
    write_csv(path/"cost.csv",cost)
    for a in MATCH:
        for j in CONTROLS:
            paired = bank_med[:,a]/bank_med[:,j]
            lo,hi=ci(np.median(paired[bidx],axis=1))
            ratios[a,j]=(storage[a]/storage[j],np.median(paired),lo,hi)
    rules, decisions = [],[]
    for metric,(rates,draws,best) in prim.items():
        for a,match in MATCH.items():
            lower,upper=ci(draws[:,a]-draws[:,best])
            accuracy_ok = rates[a]>=.9 and lower>=-.01
            cost_ok = True
            for j in CONTROLS:
                br,rt,lo,hi = ratios[a,j]
                eligible = bool(j==match or rates[j]>=rates[a]-.01)
                save = (br<=.80 and hi<=1.05) or (br<=1.05 and hi<=.80)
                if eligible and not save:
                    cost_ok = False
                rules.append(dict(metric=metric,field=ARMS[a],control=ARMS[j],included=eligible,
                                  bytes_ratio=br,median_time_ratio=rt,lo95=lo,hi95=hi,
                                  cost_win=bool(save)))
            decisions.append(dict(metric=metric,field=ARMS[a],accuracy_pct=rates[a]*100,
                            best=ARMS[best],gap_pp=(rates[a]-rates[best])*100,lo95_pp=lower*100,
                            hi95_pp=upper*100,accuracy_ok=bool(accuracy_ok),cost_ok=cost_ok,
                            win=bool(accuracy_ok and cost_ok)))
    write_csv(path/"cost_comparisons.csv",rules)
    write_csv(path/"decision.csv",decisions)
    dump(path/"outcome.json",dict(any_win=any(d["win"] for d in decisions),
         primary_family=FAMILY[0],primary_sigma=SIG[1],queries=int(np.prod(p.shape[:3])*N),
         decisions_checked=int(p[...,0].size),latency_calls=int(ns.size),
         input_hashes={name:sha(path/name) for name in
          ("decisions.npz","timing.npz","counts.csv","storage.csv","checks.json")}))
    print((path/"decision.csv").read_text(),(path/"cost.csv").read_text())

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("results",type=Path)
    measure(parser.parse_args().results)
