/* Step 2: score recovery with the reader taken straight from index.html, then store the averages in plates.json. */
const fs=require('fs'),R=require('path').join(__dirname,'..')+'/',N=64,S=192,C=S*S;let F,M;
const H=fs.readFileSync(R+'index.html','utf8');
const read=new Function('N','S','g',H.slice(H.indexOf('function read('),H.indexOf('function decode(')).replace(/\bM\[s\]/g,'g.M[s]').replace(/\bF\[s\]/g,'g.F[s]')+';return read');
const g={},rd=read(N,S,g);const J=JSON.parse(fs.readFileSync(R+'plates.json'));const[m,...P]=J;
let z=12345;const rnd=()=>{z=(z+0x6D2B79F5)|0;let t=Math.imul(z^z>>>15,1|z);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
const t0=Date.now();let calls=0;
for(const p of P){const b=Buffer.from(p.f,'base64');g.F=Float32Array.from({length:C},(_,i)=>b.readInt16LE(i*2)/32767);p.mean_match=[];
 for(const d of[0,.5,.8,.9,.95,.98]){const r=[];for(let k=0;k<(d?40:1);k++){g.M=new Uint8Array(C);for(let i=0;i<C;i++)g.M[i]=rnd()>=d?1:0;p.pos.forEach(([x,y],i)=>{const u=rd(x,y);calls++;let q=0;for(let a=0;a<N;a++)q+=u[a]*m.v[i][a];r.push(Math.abs(q))})}
 r.sort((a,b)=>a-b);const mean=r.reduce((a,b)=>a+b)/r.length;p.mean_match.push(+mean.toFixed(4));console.log(p.name,d,'mean',mean.toFixed(4),'median',r[r.length>>1].toFixed(4),'worst',r[0].toFixed(4),'>=.99:',(r.filter(x=>x>=.99).length/r.length).toFixed(2))}}
console.log('ms/plate',(Date.now()-t0)/calls*9);
fs.writeFileSync(R+'plates.json','[\n'+J.map(x=>JSON.stringify(x)).join(',\n')+'\n]\n');
