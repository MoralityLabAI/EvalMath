// EVALSA-04: finite stopping and constructed-trace controller pilot. Node >=20.
import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
function seq(n){return Array.from({length:n},(_,i)=>i)}

function check(p,m){if(!p)throw Error(m)}

function partitions(keys){const m=new Map();return keys.map(k=>{const s=JSON.stringify(k);if(!m.has(s))m.set(s,m.size);return m.get(s)})}

function count(p){return new Set(p).size}

function exactDP(M,H){const D=M.den,n=M.reward.length;const V=[M.reward.slice()],P=[seq(n).map(()=>-1)];for(let d=1;d<=H;d++){const scale=D**d;const values=[],pol=[];for(let x=0;x<n;x++){let best=M.reward[x]*scale,aBest=-1;for(let a=0;a<M.actions.length;a++){const A=M.actions[a];const q=A.rows[x].reduce((s,p,y)=>s+p*V[d-1][y],0)-A.cost[x]*scale;if(q>best){best=q;aBest=a}}values.push(best);pol.push(aBest)}V.push(values);P.push(pol)}return {V,P}}

function brute(M,x,d){const scale=M.den**d;let best=M.reward[x]*scale;if(d)for(const A of M.actions){let v=-A.cost[x]*scale;for(let y=0;y<M.reward.length;y++)if(A.rows[x][y])v+=A.rows[x][y]*brute(M,y,d-1);best=Math.max(best,v)}return best}

function buildQuotient(M,H){const n=M.reward.length;const q=[partitions(M.reward)];for(let d=1;d<=H;d++){const prev=q[d-1],k=count(prev);q.push(partitions(seq(n).map(x=>[M.reward[x],...M.actions.map(A=>{let p=Array(k).fill(0);for(let y=0;y<n;y++)p[prev[y]]+=A.rows[x][y];return [A.cost[x],p]})])))}return q}

function quotientDP(M,H,q){const D=M.den,V=[],P=[];for(let d=0;d<=H;d++){const reps=seq(count(q[d])).map(i=>q[d].indexOf(i));const value=[],policy=[];for(const x of reps){let best=M.reward[x]*D**d,bestA=-1;if(d)for(let a=0;a<M.actions.length;a++){const A=M.actions[a],mass=Array(count(q[d-1])).fill(0);A.rows[x].forEach((p,y)=>mass[q[d-1][y]]+=p);const score=mass.reduce((s,p,i)=>s+p*V[d-1][i],0)-A.cost[x]*D**d;if(score>best){best=score;bestA=a}}value.push(best);policy.push(bestA)}V.push(value);P.push(policy)}return {V,P}}

function residualCheck(M,dp,H){const D=M.den,n=M.reward.length;let hat=dp.V[0].slice(),bound=0,checks=0,certified=0;for(let d=1;d<=H;d++){const scale=D**d;let newHat=dp.V[d].map((v,x)=>v+((x+d)%3-1)*scale);let residual=0;for(let x=0;x<n;x++){const scores=[M.reward[x]*scale,...M.actions.map(A=>A.rows[x].reduce((s,p,y)=>s+p*hat[y],0)-A.cost[x]*scale)];const best=Math.max(...scores);residual=Math.max(residual,Math.abs(newHat[x]-best));const ranked=seq(scores.length).sort((i,j)=>scores[j]-scores[i]||i-j);if(scores[ranked[0]]-scores[ranked[1]]>2*D*bound){check(dp.P[d][x]===ranked[0]-1,"margin certificate");certified++}}bound=D*bound+residual;for(let x=0;x<n;x++){check(Math.abs(newHat[x]-dp.V[d][x])<=bound,"residual bound");checks++}hat=newHat}return {checks,certified}}

function exactSweep(){let systems=0,dpChecks=0,quotientChecks=0,residualChecks=0,certified=0,compressed=0;const rows=[[0,2],[1,1],[2,0]];const matrices=rows.flatMap(a=>rows.map(b=>[a,b]));for(const A of matrices)for(const B of matrices)for(let r0=0;r0<3;r0++)for(let r1=0;r1<3;r1++)for(let c0=0;c0<2;c0++)for(let c1=0;c1<2;c1++){const M={den:2,reward:[r0,r1],actions:[{rows:A,cost:[c0,c0]},{rows:B,cost:[c1,c1]}]},H=3;const dp=exactDP(M,H),q=buildQuotient(M,H),qd=quotientDP(M,H,q);systems++;for(let d=0;d<=H;d++){if(count(q[d])<2)compressed++;for(let x=0;x<2;x++){check(dp.V[d][x]===brute(M,x,d),"brute stopping");dpChecks++;check(dp.V[d][x]===qd.V[d][q[d][x]]&&dp.P[d][x]===qd.P[d][q[d][x]],"quotient value and action");quotientChecks++}}const r=residualCheck(M,dp,H);residualChecks+=r.checks;certified+=r.certified}
const M={den:2,reward:[0,0,0,10],actions:[{cost:[2,2,2,2],rows:[[0,2,0,0],[0,0,2,0],[0,0,0,2],[0,0,0,2]]}]},d=exactDP(M,3);check(d.V[3][0]===4*8&&d.P[3][0]===0,"delayed value");check(d.V[1][0]===0,"one-step stop");const clone={den:2,reward:[0,0,0,0,10,10],actions:[{cost:[2,2,2,2,2,2],rows:[[0,0,1,1,0,0],[0,0,2,0,0,0],[0,0,0,0,2,0],[0,0,0,0,1,1],[0,0,0,0,2,0],[0,0,0,0,0,2]]}]};const q=buildQuotient(clone,3),v=exactDP(clone,3),qv=quotientDP(clone,3,q);for(let h=0;h<=3;h++)for(let x=0;x<6;x++)check(v.V[h][x]===qv.V[h][q[h][x]],"clone quotient");
return {systems,dpChecks,quotientChecks,residualChecks,certified,compressedStrata:compressed,delayedWitness:{rewards:[0,0,0,10],cost:2,oneStepValue:d.V[1][0]/2,threeStepValue:d.V[3][0]/8,oracleAction:"continue",myopicAction:"stop"},cloneCounts:q.map(count)}}

function rng(seed){let s=seed>>>0;return n=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return (s>>>8)%n}}

function generate(split){const [lo,hi,seed,per]=split==="train"?[6,10,4201,80]:split==="dev"?[11,12,8301,40]:[13,16,12101,80];const next=rng(seed);const roots=[];for(const family of ["delayed","dead","gradual","overshoot","decoy"]){for(let i=0;i<per;i++){const H=lo+next(hi-lo+1),base=25+next(16),step=5+next(7),gain=42+next(21),delay=2+next(H-2),cost=[3,6,9,12][i%4];const reward=[],work=[];for(let t=0;t<=H;t++){let r=base,w=0;if(family==="delayed"){r=base+(t>=delay?gain:0);w=Math.max(0,delay-t)}else if(family==="dead"){r=base;w=0}else if(family==="gradual"){r=base+step*Math.min(t,delay);w=Math.max(0,delay-t)}else if(family==="overshoot"){r=base+step*Math.min(t,delay)-Math.max(0,t-delay)*step;w=Math.max(0,delay-t)}else{r=base+(t===1?step:0)+(t>=delay?gain:0);w=Math.max(0,delay-t)}reward.push(Math.min(100,Math.max(0,r)));work.push(w)}roots.push({id:`${split}-${family}-${i}`,split,family,H,cost,reward,work})}}return roots}

function pathOracle(r){const V=Array(r.H+1),P=Array(r.H+1);V[r.H]=r.reward[r.H];P[r.H]=false;for(let t=r.H-1;t>=0;t--){const cont=V[t+1]-r.cost;P[t]=cont>r.reward[t];V[t]=Math.max(r.reward[t],cont)}return {V,P}}

function features(r,t,monitor){const a=[1,r.reward[t]/100,(r.reward[t]-(t?r.reward[t-1]:r.reward[t]))/20,t/16,(r.H-t)/16,r.cost/12,(r.reward[t]/100)*(r.cost/12)];if(monitor){a.push(r.work[t]>0?1:0,r.work[t]/16,r.work[t]*r.cost/100)}return a}

function sigmoid(z){return 1/(1+Math.exp(-Math.max(-40,Math.min(40,z))))}

function prob(weights,f){return sigmoid(weights.reduce((a,w,i)=>a+w*f[i],0))}

function fit(roots,monitor){const rows=roots.flatMap(r=>{const o=pathOracle(r);return seq(r.H).map(t=>({f:features(r,t,monitor),y:o.P[t]?1:0}))});const w=Array(rows[0].f.length).fill(0);for(let epoch=0;epoch<400;epoch++){const grad=Array(w.length).fill(0);for(const row of rows){const e=prob(w,row.f)-row.y;for(let j=0;j<w.length;j++)grad[j]+=e*row.f[j]}for(let j=0;j<w.length;j++)w[j]-=0.6*(grad[j]/rows.length+(j?0.003*w[j]:0))}return w.map(x=>Number(x.toFixed(12)))}

function rollout(r,policy){const o=pathOracle(r);let t=0;while(t<r.H&&policy(r,t))t++;const net=r.reward[t]-r.cost*t;check(o.V[0]>=net,"oracle dominates policy");return {net,regret:o.V[0]-net,visits:t,reward:r.reward[t],earlyMiss:o.P[t]?1:0}}

function metrics(roots,policy){const sums={net:0,regret:0,visits:0,reward:0,earlyMiss:0};for(const r of roots){const a=rollout(r,policy);for(const k of Object.keys(sums))sums[k]+=a[k]}return {n:roots.length,...Object.fromEntries(Object.entries(sums).map(([k,v])=>[k,Number((v/roots.length).toFixed(6))]))}}

function calibrate(dev,w,monitor){let best={threshold:0,regret:Infinity};for(let k=1;k<20;k++){const threshold=k/20,score=metrics(dev,(r,t)=>prob(w,features(r,t,monitor))>=threshold);if(score.regret<best.regret){best={threshold,regret:score.regret}}}return best}

function chooseFixed(dev){let best={depth:0,regret:Infinity};for(let d=0;d<=16;d++){const m=metrics(dev,(r,t)=>t<d);if(m.regret<best.regret)best={depth:d,regret:m.regret}}return best}

function learnedSweep(){const train=generate("train"),dev=generate("dev"),test=generate("test");const weights={visible:fit(train,false),monitor:fit(train,true)},cal={visible:calibrate(dev,weights.visible,false),monitor:calibrate(dev,weights.monitor,true),fixed:chooseFixed(dev)};const policies={oracle:(r,t)=>pathOracle(r).P[t],myopic:(r,t)=>r.reward[t+1]-r.reward[t]>r.cost,stop:()=>false,full:()=>true,fixed:(r,t)=>t<cal.fixed.depth,visible:(r,t)=>prob(weights.visible,features(r,t,false))>=cal.visible.threshold,monitor:(r,t)=>prob(weights.monitor,features(r,t,true))>=cal.monitor.threshold};const all=Object.fromEntries(Object.entries(policies).map(([k,p])=>[k,metrics(test,p)]));const families=Object.fromEntries(["delayed","dead","gradual","overshoot","decoy"].map(f=>[f,Object.fromEntries(Object.entries(policies).map(([k,p])=>[k,metrics(test.filter(r=>r.family===f),p)]))]));const pairs=test.filter(r=>r.family==="delayed"||r.family==="dead");let visibleAlias=0;const deadKeys=new Set(pairs.filter(r=>r.family==="dead").map(r=>JSON.stringify([r.H,r.cost,r.reward[0]])));for(const r of pairs.filter(r=>r.family==="delayed"))if(deadKeys.has(JSON.stringify([r.H,r.cost,r.reward[0]]))&&pathOracle(r).P[0])visibleAlias++;const trainRows=train.reduce((s,r)=>s+r.H,0);return {scope:"constructed reward traces and planted work register; no neural checkpoint",roots:{train:train.length,dev:dev.length,test:test.length},trainRows,weights,cal,test:all,families,visibleAliasRoots:visibleAlias}}

function stable(v){if(Array.isArray(v))return v.map(stable);if(v&&typeof v==="object")return Object.fromEntries(Object.keys(v).sort().map(k=>[k,stable(v[k])]));return v}

export {exactDP,buildQuotient,quotientDP,pathOracle,generate,features,fit,rollout,metrics};
const report=()=>({exact:exactSweep(),learned:learnedSweep()});
function exportTrain(path){const roots=generate('train');const rows=roots.flatMap(r=>{const o=pathOracle(r);return seq(r.H).map(t=>({schema:'evalsa04.synthetic_stop.v1',root:r.id,split:r.split,synthetic:true,visit:t,horizon:r.H,cost:r.cost,readout:r.reward[t],prior_readout:t?r.reward[t-1]:null,work_register:r.work[t],oracle_action:o.P[t]?'CONTINUE':'STOP',oracle_value:o.V[t],stop_value:r.reward[t],continue_value:o.V[t+1]-r.cost}))});const payload=rows.map(x=>JSON.stringify(x)).join('\n')+'\n';writeFileSync(path,payload);console.log(JSON.stringify({rows:rows.length,roots:roots.length,sha256:createHash('sha256').update(payload).digest('hex')}));}
if(process.argv.includes('--check')){const actual=report(),saved=JSON.parse(readFileSync(new URL('./report.json',import.meta.url),'utf8'));check(JSON.stringify(stable(actual))===JSON.stringify(stable(saved)),'receipt mismatch');console.log(JSON.stringify(actual,null,2));}
else if(process.argv[2]==='--export-train')exportTrain(process.argv[3]);
