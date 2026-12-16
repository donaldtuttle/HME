"""Plot the measured joint maxima. Requires Matplotlib only for this figure."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
HERE=Path(__file__).resolve().parent
with (HERE/'frontiers.csv').open() as f:
    values={(r['layout'],r['decoder'],int(r['pct_loss'])):int(r['joint_max']) if r['joint_max'] else None for r in csv.DictReader(f)}
navy='#162c40'
muted='#455d70'
teal='#00796b'
blue='#2c62a9'
gold='#995500'
fig=plt.figure(figsize=(12,7.45),dpi=150,facecolor='#f8fafc')
ax=fig.add_axes((0,0,1,1))
ax.set_xlim(0,12)
ax.set_ylim(0,7.45)
ax.axis('off')
def txt(x,y,s,sz=11,c=navy,weight='normal',ha='left'):
    ax.text(x,y,s,fontsize=sz,color=c,fontweight=weight,ha=ha,va='center',fontfamily='DejaVu Sans')
txt(.48,7.03,'HME    /    SYNTHETIC RECALL                                     128 BANKS     ·     32–192 WRITES     ·     266,304-BYTE LIMIT',10,muted,'bold')
txt(.46,6.52,'How many memories clear 90% recall?',23,navy,'bold')
txt(.48,6.08,'Each decoder stays fixed. A load must pass at the listed loss and every lower loss tested.',12,muted)
txt(.49,5.57,'Decoder',11,navy,'bold')
ax.scatter([2.42,4.55],[5.57,5.57],s=54,c=[teal,blue])
txt(2.58,5.57,'HME field',10,teal,'bold')
txt(4.71,5.57,'Packed real',10,blue,'bold')
txt(7.06,5.57,'Each bar shows the highest passing load.',10,muted)
methods=['ridge','tau0','tau.003','tau.01','tau.03','tau.1']
desc=['Ridge','Cutoff 0','Cutoff 0.003','Cutoff 0.01','Cutoff 0.03','Cutoff 0.1']
cols=[2.40,5.55,8.70]
for i,(x,loss) in enumerate(zip(cols,(0,1,5))):
    txt(x,5.08,'Intact' if not loss else f'{loss}% cells erased',12,navy,'bold')
for i,(method,label) in enumerate(zip(methods,desc)):
    yy=4.63-.536*i
    txt(.48,yy,label,11,navy)
    for x,loss in zip(cols,(0,1,5)):
        for y,layout,col in [(yy+.10,'field',teal),(yy-.10,'packed',blue)]:
            num=values[layout,method,loss]
            if num is None:
                txt(x+.03,y,'No pass',9,muted)
                continue
            width=2.44*num/192
            ax.barh(y,width,height=.127,left=x,color=col)
            txt(x+width+.075,y,str(num),9,col,'bold')
    ax.plot([.48,11.54],[yy-.265]*2,c='#dee6eb',lw=.9)
yy=1.39
txt(.48,yy,'Coded packed¹',11,gold,'bold')
for x in cols:
    num=values['packed','ridge',0]
    width=2.44*num/192
    ax.barh(yy,width,height=.175,left=x,color=gold)
    txt(x+width+.075,yy,str(num),10,gold,'bold')
txt(.48,.92,'¹ Exact repair was tested at 172 writes. The rest of this row follows from the 846-cell erasure guarantee.',10,muted)
txt(.48,.60,'Cutoffs multiply the write count. Each hit requires all 64 signs. All losses erase a fixed number of 16-byte cells.',10,muted)
txt(.48,.28,'Protected header. Exploratory comparison. The ordinary ridge row keeps negative eigenvalues.',10,muted)
fig.savefig(HERE/'HME-Recall-Frontier.png',dpi=170,facecolor=fig.get_facecolor())
