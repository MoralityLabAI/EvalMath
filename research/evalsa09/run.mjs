// EVALSA-09 exact capacity/exposure and fitted tied recurrent filter. Node >=20.
import {readFileSync} from 'node:fs';
function seq(n){return Array.from({length:n},(_,i)=>i)}

function check(x,m){if(!x)throw Error(m)}

function pop(x){let c=0;for(;x;x&=x-1)c++;return c}

function parity(x){return pop(x)&1}

function rank(rows,n){const piv=Array(n).fill(0);let r=0;for(let x of rows)for(let j=n-1;j>=0;j--)if(x&(1<<j)){if(piv[j])x^=piv[j];else{piv[j]=x;r++;break}}return r}

function sum(x){return x.reduce((a,b)=>a+b,0)}

function observe(rows,x){return rows.reduce((a,r,i)=>a|(parity(r&x)<<i),0)}

function capacitySweep(){let cases=0,decoderChecks=0;for(let n=1;n<=3;n++){const forms=seq((1<<n)-1).map(i=>i+1);for(let mask=0;mask<(1<<forms.length);mask++){const rows=forms.filter((_,j)=>mask&(1<<j)),s=rank(rows,n);for(let r=1;r<=n;r++){const target=seq(r).map(i=>1<<i),k=r+s-rank([...rows,...target],n),q=1<<r,table=new Map();for(let x=0;x<(1<<n);x++){const y=observe(rows,x),z=observe(target,x);if(!table.has(y))table.set(y,Array(q).fill(0));table.get(y)[z]++}for(let M=0;M<=r;M++){let best=0;for(let dec=1;dec<(1<<q);dec++)if(pop(dec)<=1<<M){let correct=0;for(const a of table.values()){let m=0;for(let z=0;z<q;z++)if(dec&(1<<z))m=Math.max(m,a[z]);correct+=m}best=Math.max(best,correct);decoderChecks++}check(best===2**(n+Math.min(k,M)-r),"capacity exact");cases++}}}}return {cases,decoderChecks}}

function rankCounts(p,N){let c=Array(p+1).fill(0);c[0]=1;for(let i=0;i<N;i++){const d=Array(p+1).fill(0);for(let r=0;r<=p;r++){d[r]+=c[r]*(2**r-1);if(r<p)d[r+1]+=c[r]*(2**p-2**r)}c=d}return c}

function rankExposure(){let cases=0,sequences=0;for(let p=1;p<=3;p++)for(let N=0;N<=5;N++){const brute=Array(p+1).fill(0);function rec(rows){if(rows.length===N){brute[rank(rows,p)]++;sequences++;return}for(let v=1;v<2**p;v++)rec([...rows,v])}rec([]);check(JSON.stringify(brute)===JSON.stringify(rankCounts(p,N)),"rank count recurrence");cases++}const p=8;let prob=Array(p+1).fill(0);prob[0]=1;const rows=[];for(let N=0;N<=32;N++){if([0,1,2,4,8,12,16,24,32].includes(N)){const known=sum(prob.map((v,r)=>v*(2**r-1)/(2**p-1))),meanRank=sum(prob.map((v,r)=>v*r));rows.push({N,meanRank:Number(meanRank.toFixed(8)),targetError:Number(((1-known)/2).toFixed(8)),fullRank:Number(prob[p].toFixed(8))})}const next=Array(p+1).fill(0);for(let r=0;r<=p;r++){next[r]+=prob[r]*(2**r-1)/(2**p-1);if(r<p)next[r+1]+=prob[r]*(2**p-2**r)/(2**p-1)}prob=next;check(Math.abs(sum(prob)-1)<1e-10,"rank distribution")}return {cases,sequences,p,rows}}

function rng(seed){let x=seed>>>0;return ()=>{x=(Math.imul(x,1664525)+1013904223)>>>0;return x/4294967296}}

function perm(n,seed){const rand=rng(seed),a=seq(n);for(let j=n-1;j>0;j--){const k=Math.floor(rand()*(j+1));[a[j],a[k]]=[a[k],a[j]]}return a}

function vector(w){return Array(w).fill(0)}

function matrix(w){return seq(w).map(()=>vector(w))}

function forward(params,w,d){const A=params.slice(0,w*w),B=params.slice(w*w,2*w*w),v=params.slice(2*w*w);const C=[[[1,...Array(w-1).fill(0)]]];for(let t=1;t<=d;t++){const prev=C[t-1],cur=seq(t+1).map(()=>vector(w));for(let j=0;j<=t;j++)for(let i=0;i<w;i++)for(let k=0;k<w;k++){if(j<t)cur[j][i]+=A[i*w+k]*prev[j][k];if(j>0)cur[j][i]+=B[i*w+k]*prev[j-1][k]}C.push(cur)}const coeff=C[d].map(c=>sum(c.map((x,i)=>x*v[i])));return {A,B,v,C,coeff}}

function backward(f,g,w,d){const {A,B,v,C}=f,grad=Array(2*w*w+w).fill(0);let delta=g.map(z=>v.map(x=>x*z));for(let j=0;j<=d;j++)for(let i=0;i<w;i++)grad[2*w*w+i]+=g[j]*C[d][j][i];for(let t=d;t>=1;t--){const prev=C[t-1],next=seq(t).map(()=>vector(w));for(let j=0;j<=t;j++)for(let i=0;i<w;i++)for(let k=0;k<w;k++){const a=delta[j][i];if(j<t){grad[i*w+k]+=a*prev[j][k];next[j][k]+=A[i*w+k]*a}if(j>0){grad[w*w+i*w+k]+=a*prev[j-1][k];next[j-1][k]+=B[i*w+k]*a}}delta=next}return grad}

function input(row,d){return seq(d+1).map(j=>row&(1<<j)?1:-1)}

function target(row){return row&8?1:0}

function logistic(z){if(z>=0)return 1/(1+Math.exp(-z));const e=Math.exp(z);return e/(1+e)}

function loss(z,y){return Math.max(z,0)-z*y+Math.log1p(Math.exp(-Math.abs(z)))}

function prepare(rows,d){return rows.map(row=>({x:input(row,d),y:target(row)}))}

function batch(f,data){const g=Array(f.coeff.length).fill(0);let nll=0,correct=0;for(const {x,y} of data){const z=sum(x.map((a,j)=>a*f.coeff[j])),e=logistic(z)-y;nll+=loss(z,y);correct+=Number((z>=-1e-10?1:0)===y);for(let j=0;j<g.length;j++)g[j]+=e*x[j]}return {g:g.map(x=>x/data.length),nll:nll/data.length,accuracy:correct/data.length}}

function init(w,seed){const rnd=rng(seed),p=[];for(let j=0;j<2*w*w;j++)p.push((j% (w*w)%(w+1)===0?.48:0)+(.12/Math.sqrt(w))*(rnd()*2-1));for(let i=0;i<w;i++)p.push(.3*(rnd()*2-1));return p}

function round(x){return Number(x.toFixed(6))}

function train(w,d,rows,seed){const data=prepare(rows,d),p=init(w,seed),m=p.map(()=>0),v=p.map(()=>0);let updates=0;for(let t=1;t<=300;t++){const f=forward(p,w,d),b=batch(f,data),g=backward(f,b.g,w,d);const norm=Math.sqrt(sum(g.map(x=>x*x))),scale=Math.min(1,5/(norm||1));for(let j=0;j<p.length;j++){const z=g[j]*scale;m[j]=.9*m[j]+.1*z;v[j]=.999*v[j]+.001*z*z;p[j]-=.025*(m[j]/(1-.9**t))/(Math.sqrt(v[j]/(1-.999**t))+1e-8)}updates++}const f=forward(p,w,d),tr=batch(f,data),te=batch(f,prepare(seq(128).map(x=>x|128),d));check(p.every(Number.isFinite)&&Number.isFinite(te.nll),"nonfinite fit");if(d<3)check(te.accuracy===.5,"causal chance");return {w,d,N:rows.length,seed,params:p.length,updates,processedExamples:rows.length*updates,uniqueVisible:new Set(rows.map(x=>x&((1<<(d+1))-1))).size,trainAccuracy:round(tr.accuracy),testAccuracy:round(te.accuracy),trainNll:round(tr.nll),testNll:round(te.nll),coeff:f.coeff.map(round)}}

function gradCheck(){let checks=0,maxError=0;for(const w of [1,2,4])for(const d of [1,3,5]){const p=init(w,531+w*10+d),data=prepare([0,3,8,15,33,58],d),f=forward(p,w,d),g=backward(f,batch(f,data).g,w,d);for(let i=0;i<p.length;i++){const q=p.slice(),r=p.slice();q[i]+=1e-5;r[i]-=1e-5;const fd=(batch(forward(q,w,d),data).nll-batch(forward(r,w,d),data).nll)/2e-5;const err=Math.abs(fd-g[i]);check(err<1e-6,"gradient check");maxError=Math.max(maxError,err);checks++}}return {checks,maxError:Number(maxError.toExponential(3))}}

function constructive(){const cases=[];for(const d of [3,4,5,6]){const w=4,p=Array(2*w*w+w).fill(0);p[3*w+3]=1;for(let j=0;j<3;j++)p[w*w+(j+1)*w+j]=1;p[2*w*w+3]=1;const f=forward(p,w,d);check(f.coeff.every((x,i)=>x===Number(i===3)),"explicit route");cases.push({d,coeff:f.coeff})}const f=forward([0,1,1],1,3);check(JSON.stringify(f.coeff)==="[0,0,0,1]","scalar route");return cases}

function modelSweep(){const fits=[];for(const seed of [17,43,91]){const order=perm(128,seed);for(const N of [8,32,128])for(const w of [1,4])for(const d of [1,3,5])fits.push(train(w,d,order.slice(0,N),seed+100*w+d))}const groups=[];for(const N of [8,32,128])for(const w of [1,4])for(const d of [1,3,5]){const fs=fits.filter(f=>f.N===N&&f.w===w&&f.d===d),m=k=>round(sum(fs.map(f=>f[k]))/fs.length);groups.push({N,w,d,params:fs[0].params,uniqueVisible:m("uniqueVisible"),accuracy:m("testAccuracy"),nll:m("testNll"),minAcc:Math.min(...fs.map(f=>f.testAccuracy)),maxAcc:Math.max(...fs.map(f=>f.testAccuracy))})}return {fits:fits.length,updates:sum(fits.map(f=>f.updates)),processedExamples:sum(fits.map(f=>f.processedExamples)),groups,receipts:fits,gradients:gradCheck(),constructive:constructive()}}

function report(){return {capacity:capacitySweep(),exposure:rankExposure(),student:modelSweep()}}

export {capacitySweep,rankExposure,forward,backward,train,report};
function compare(a,b,path='root'){if(typeof a==='number'&&typeof b==='number'){check(Math.abs(a-b)<=1e-6*Math.max(1,Math.abs(b)),`numeric receipt ${path}: ${a} vs ${b}`);return}if(a&&b&&typeof a==='object'&&typeof b==='object'){check(JSON.stringify(Object.keys(a))===JSON.stringify(Object.keys(b)),`keys ${path}`);for(const k of Object.keys(a))compare(a[k],b[k],path+'.'+k);return}check(a===b,`receipt ${path}`)}
if(process.argv.includes('--check')){const r=report(),saved=JSON.parse(readFileSync(new URL('./report.json',import.meta.url),'utf8'));compare(r,saved);console.log(JSON.stringify({capacity:r.capacity,exposure:r.exposure,student:{fits:r.student.fits,updates:r.student.updates,processedExamples:r.student.processedExamples,groups:r.student.groups,gradients:r.student.gradients}},null,2));}
