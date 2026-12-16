"""Binomial tail budget for a protected header and independent cell erasures."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'frontier_study'))
from independent_loss import over_budget
n,limit=16641,846
lo,hi=.04,.05
for _ in range(46):
    mid=(lo+hi)/2
    if over_budget(n,mid,limit)>.001:
        hi=mid
    else:
        lo=mid
print('Per-cell probability at 99.9% complete recovery:',lo)
print('Fixed-count rate:',limit/n)
for p in (.045,lo,.05):
    print('p, P(more than 846), P(repair)',p,over_budget(n,p,limit),1-over_budget(n,p,limit))
