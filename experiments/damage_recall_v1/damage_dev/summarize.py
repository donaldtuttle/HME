"""Recompute summaries and validate the pilot without the HME source."""
import csv, hashlib,json
from pathlib import Path
from collections import defaultdict
import numpy as np

root=Path(__file__).resolve().parent
def read(n):
    with (root/n).open(newline='') as stream:
        return list(csv.DictReader(stream))
def write(n,rows):
    with (root/n).open('w',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def verify(valid,key):
    if not valid:raise ValueError(key)
def hash_file(n):
    return hashlib.sha256((root/n).read_bytes()).hexdigest()
plan=json.loads((root/'lock.json').read_text())
for n in ['PLAN.md','damage.py']:
    verify(plan[n]==hash_file(n),n)
verify(json.loads((root/'followup_plan.json').read_text())['hash']==hash_file('followup.py'),'followup')
checks=read('checks.csv')
verify(len(checks)==240,'checks')
verify(max(float(t['clean_path_max_score_error']) for t in checks)<1e-8,'intact scores')
verify(max(float(t['direct_patch_max_error']) for t in checks)<1e-9,'patch')
output=[]
differences=[]
shots={}
for file,N,size in [('trials.csv',24,18720),('followup.csv',128,4608)]:
    group=defaultdict(dict)
    inputs=read(file)
    verify(len(inputs)==size,'length')
    for row in inputs:
        n=int(row.get('n',64))
        key=(n,row.get('damage','random'),int(row['loss']),row['decoder'],row['arm'])
        i=int(row['bank'])
        verify(i not in group[key],'duplicate')
        values=[int(row['whole'])/n,int(row['bits'])/(64*n),float(row['rmse'])]
        if 'energy_lost' in row:values.append(float(row['energy_lost']))
        group[key][i]=values
    arrays={}
    for k in sorted(group):
        n,d,loss,decoder,arm=k
        x=np.array([group[k][i] for i in range(N)])
        verify(np.isfinite(x).all(),'finite')
        verify(len(x)==N,'coverage')
        arrays[k]=x
        if loss==100:verify((x[:,0]==0).all() and np.allclose(x[:,2],1),'erasure')
        output.append(dict(input=file,n=n,damage=d,loss=loss,decoder=decoder,arm=arm,banks=N,
                    word_recall=x[:,0].mean(),word_p05=np.quantile(x[:,0],.05),word_median=np.median(x[:,0]),
                    word_p95=np.quantile(x[:,0],.95),bit_accuracy=x[:,1].mean(),rmse_mean=x[:,2].mean(),
                    rmse_p95=np.quantile(x[:,2],.95),energy_lost=x[:,3].mean() if file=='trials.csv' else ''))
    for k in arrays:
        if k[-1]=='wl1':
            verify(np.array_equal(arrays[k][:,:2],arrays[(*k[:-1],'direct')][:,:2]),'direct control')
    if file=='followup.csv':
        draws=np.random.default_rng(771001).integers(0,128,size=(10000,128))
        for loss in [5,10]:
            s=(64,'random',loss,'truncated')
            shots[loss]=arrays[s+('fft',)][:,0]
            for arm in ('wl1','packed','orthogonal','signed_fft'):
                gap=shots[loss]-arrays[s+(arm,)][:,0]
                a,b=np.percentile(gap[draws].mean(1),[2.5,97.5])
                differences.append(dict(loss=loss,fft_minus=arm,mean=gap.mean(),low=a,high=b))
dc=read('dc.csv')
verify(len(dc)==1536,'DC length')
dcrows=[]
for method in ('fft','dc_aligned'):
    for loss in (5,10):
        for mask in ('keep_DC','random','remove_DC'):
            by={int(r['bank']):int(r['whole'])/64 for r in dc
                if (r['arm'],int(r['loss']),r['mask'])==(method,loss,mask)}
            rates=np.array([by[i] for i in range(128)])
            if method=='fft' and mask=='random':
                verify(np.array_equal(rates,shots[loss]),'DC random mask')
            dcrows.append(dict(arm=method,loss=loss,mask=mask,word_recall=rates.mean()))
write('summary.csv',output)
write('paired.csv',differences)
write('dc_summary.csv',dcrows)
print('All checks passed.',len(output),'summaries.')
