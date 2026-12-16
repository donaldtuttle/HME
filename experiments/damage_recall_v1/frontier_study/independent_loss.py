"""Sensitivity calculation for independent rather than fixed-count erasures.
Sum binomial masses by recurrence away from the mode, then normalize.
"""
from math import fsum, floor

def over_budget(n=16641,p=.05,limit=846):
    mode=floor((n+1)*p)
    weights=[0.]*(n+1)
    weights[mode]=1.
    for i in range(mode,0,-1):
        weights[i-1]=weights[i]*i*(1-p)/((n-i+1)*p)
    for i in range(mode,n):
        weights[i+1]=weights[i]*(n-i)*p/((i+1)*(1-p))
    return fsum(weights[limit+1:])/fsum(weights)

if __name__=='__main__':
    print('Probability of more than 846 losses if each of 16641 cells fails independently at p=.05:',over_budget())
