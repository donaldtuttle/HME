"""Stress the reported 1% packed cases using several symmetric eigensolvers."""
from cutoff import HERE, np, data, pack, equations, original_mask, DEV, MASK, BANKS, EPS, RHO
from scipy.linalg import eigh
import scipy, csv
from concurrent.futures import ProcessPoolExecutor

def probe(j):
    X,v,Q,_,_=data(DEV+j)
    rows=[]
    for n in (64,172):
        raw=pack(X[:n],v[:n])
        raw[original_mask(MASK,j,n,raw.size)[:round(.01*raw.size)]]=0
        g,c,q,b=equations(raw,'packed',n,Q[:n])
        assert np.array_equal(g,g.T)
        for driver in ['numpy','evr','evd','ev']:
            if driver=='numpy':
                w,V=np.linalg.eigh(g)
            else:
                w,V=eigh(g,driver=driver)
            L=c@V
            R=V.T@q.T
            for tau in (0.,EPS):
                y=((L*np.where(w>=tau*n,1/(w+RHO*n/2),0.))@R).T+b
                ok=(y>=0)==(v[:n]>0)
                rows.append((j,n,driver,tau,ok.all(1).sum(),ok.sum(),np.count_nonzero(np.abs(w)<EPS*n),
                             np.count_nonzero(w>=tau*n),np.packbits(y>=0).tobytes()))
    return rows

def main():
    with ProcessPoolExecutor(max_workers=2) as pool:
        records=[r for block in pool.map(probe,range(BANKS)) for r in block]
    baseline={(j,n,tau):bits for j,n,driver,tau,*_,bits in records if driver=='numpy'}
    audit=[list(row[:-1])+[int(row[-1]!=baseline[row[0],row[1],row[3]])] for row in records]
    with (HERE/'solver_check.csv').open('w',newline='') as f:
        out=csv.writer(f,lineterminator='\n')
        out.writerow('bank n driver tau hits bits near_zero_eigenvalues kept_eigenvalues different_signs_from_numpy'.split())
        out.writerows(audit)
    print('NumPy',np.__version__,'SciPy',scipy.__version__)
    for n in (64,172):
        for tau in (0.,EPS):
            for drv in ['numpy','evr','evd','ev']:
                rows=[r for r in audit if r[1:4]==[n,drv,tau]]
                assert len(rows)==BANKS
                print(n,tau,drv,'word recall %',sum(r[4] for r in rows)*100/(n*len(rows)),'banks with any changed sign',sum(r[-1] for r in rows),'banks with eigenvalues within tolerance of zero',sum(r[6]>0 for r in rows))

if __name__=='__main__': main()
