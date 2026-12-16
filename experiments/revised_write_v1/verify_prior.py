"""Check the two baselines and revised output against the prior benchmark."""
from pathlib import Path
import gzip,hashlib,json,struct,sys
import numpy as np
E = Path(__file__).resolve().parent/'evidence'
if __name__=='__main__':
    prior = Path(sys.argv[1]).read_bytes()
    sha = hashlib.sha256(prior).hexdigest()
    if sha!='a43fc400a77ec738935eaba652e5c797741824473811dd72b4cc3ce581728d12':
        raise ValueError('Incorrect prior record')
    data = gzip.decompress(prior)
    with np.load(E/'archive.npz') as z:
        c,d = z['counts'],z['decisions']
    offset = 0
    ticks = [0]*3
    for r in range(128):
        for targets in ((2,),(),(),(0,1),()):
            for i,n in enumerate(range(32,257)):
                size = (n+7)//8
                for j in (1,0):
                    for m in targets:
                        if (struct.unpack_from('<HH',data,offset)!=tuple(c[r,m,j,i,1:]) or
                            data[offset+4:offset+4+size]!=d[r,m,j,i,:size].tobytes()):
                            raise ValueError((r,m,n,j))
                        ticks[m] += n
                    offset += 4+size
    if offset!=len(data):
        raise ValueError('Unexpected file length')
    info = dict(sha256=sha,revised_vs_prior_expanded=ticks[0],packed_vs_prior_expanded=ticks[1],
                original_vs_prior_complex=ticks[2],word_and_bit_total_mismatches=0)
    (E/'reference_check.json').write_text(json.dumps(info,indent=2)+'\n')
    print(info)
