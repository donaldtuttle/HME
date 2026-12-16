"""Small CPU comparison for this prototype. Run alone, outside the parallel sweep."""
from benchmark import PackedReal,bank,RevisedField,real_phase,E,dump,check
from time import perf_counter_ns
import csv
import numpy as np

def once(model,key,value,test):
    field = model=='revised'
    obj = RevisedField() if field else PackedReal()
    a = perf_counter_ns()
    for k,v in zip(key,value):
        obj.write(k,v)
    b = perf_counter_ns()
    results = obj.scores(test) if field else real_phase(test)@obj.fit().T
    c = perf_counter_ns()
    return dict(method=model,write_ms=(b-a)/1e6,fit_and_batch_ms=(c-b)/1e6),results

if __name__=='__main__':
    rows = []
    for i in range(-2,20):
        k,v,q,_ = bank(132530000+i)
        methods = ['revised','packed']
        if i%2:
            methods.reverse()
        scores = []
        for name in methods:
            r,y = once(name,k[:171],v[:171],q[:171])
            scores.append(y)
            if i>=0:
                rows.append(dict(seed=132530000+i,**r))
        check(np.array_equal(scores[0]>=0,scores[1]>=0),'timed scores')
    with (E/'timing.csv').open('w',newline='') as stream:
        w = csv.DictWriter(stream,fieldnames=rows[0].keys(),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    summary = {name:{stage:float(np.median([r[stage] for r in rows if r['method']==name]))
                     for stage in ('write_ms','fit_and_batch_ms')} for name in methods}
    dump(E/'timing.json',summary)
    print(summary)
