// EVALSA-05 exact parity-probe reference. Node >=20, no dependencies.
import {readFileSync} from 'node:fs';
function seq(n){return Array.from({length:n},(_,i)=>i)}

function pop(x){let n=0;for(;x;x&=x-1)n++;return n}

function parity(x){return pop(x)%2}

function check(p,m){if(!p)throw Error(m)}

function sum(xs){return xs.reduce((a,b)=>a+b,0)}

function subs(s){return seq(s+1).filter(x=>(x&s)===x)}

function masses(n,T,S){const D=2**(n+1);return subs(S).map(y=>sum(seq(2**n).filter(x=>(x&S)===y).map(x=>T===0?2:parity(x&T)?1:3)))}

function exactMarginals(){let pairs=0,conditionalChecks=0,covered=0,uncovered=0;for(let n=2;n<=5;n++){const N=2**n,D=2*N;for(let T=1;T<N;T++)for(let S=0;S<N;S++){const p=masses(n,0,S),q=masses(n,T,S),ys=subs(S),hit=(T&S)===T;check(sum(p)===D&&sum(q)===D,"normalized");for(let i=0;i<p.length;i++){check(hit?q[i]*2===p[i]*(parity(ys[i]&T)?1:3):p[i]===q[i],"exact parity marginal")}pairs++;if(hit)covered++;else uncovered++;for(let b=1;b<N;b*=2)if(!(S&b)){const Sn=S|b,qn=masses(n,T,Sn),yn=subs(Sn),completes=!hit&&(Sn&T)===T;for(let i=0;i<ys.length;i++){const z=ys[i],m0=qn[yn.indexOf(z)],m1=qn[yn.indexOf(z|b)];check(m0+m1===q[i],"conditional sum");if(completes){check(4*m0===q[i]*(parity(z&T)?1:3)&&4*m1===q[i]*(parity(z&T)?3:1),"conditional completion")}else check(2*m0===q[i]&&2*m1===q[i],"conditional uniform");conditionalChecks++}}}}return {pairs,conditionalChecks,covered,uncovered}}

function dot(a,b){return sum(a.map((x,i)=>x*b[i]))}

function covers(T,S){return (T&S)===T}

function exactCertificates(){const cases=[{name:"three pair interactions, max bundle two",targets:[3,5,6],probes:[1,2,3,4,5,6],costs:[1,1,2,1,2,2],primal:[0,0,1,0,1,1],dual:[2,2,2],den:1},{name:"three pair interactions, full bundle allowed",targets:[3,5,6],probes:[1,2,3,4,5,6,7],costs:[1,1,2,1,2,2,3],primal:[0,0,0,0,0,0,1],dual:[1,1,1],den:1},{name:"singleton alternatives, only pair bundles",targets:[1,2,4],probes:[3,5,6],costs:[2,2,2],primal:[1,1,1],dual:[2,2,2],den:2},{name:"overlapping interactions with setup cost",targets:[3,6],probes:[3,6,7],costs:[4,4,5],primal:[0,0,1],dual:[2,3],den:1}];return cases.map(c=>{check(c.primal.every(x=>x>=0)&&c.dual.every(x=>x>=0),"nonnegative");for(const T of c.targets)check(sum(c.probes.map((S,j)=>covers(T,S)?c.primal[j]:0))>=c.den,"primal cover");for(let j=0;j<c.probes.length;j++)check(sum(c.targets.map((T,i)=>covers(T,c.probes[j])?c.dual[i]:0))<=c.costs[j]*c.den,"dual cover");const objective=dot(c.costs,c.primal);check(objective===sum(c.dual),"zero duality gap");let integer=Infinity;for(let m=0;m<2**c.probes.length;m++){const picked=c.probes.filter((_,i)=>m&(1<<i));if(c.targets.every(T=>picked.some(S=>covers(T,S))))integer=Math.min(integer,sum(c.costs.filter((_,i)=>m&(1<<i))))}return {...c,fractional:objective/c.den,integer}})}

function probeTable(n,targets,probes){return probes.map(S=>{const rows=[0,...targets].map(T=>masses(n,T,S));return {S,rows:seq(rows[0].length).map(y=>rows.map(r=>r[y]))}})}

function terminal(w,L){const alt=sum(w.slice(1));return {v:L*Math.min(w[0],alt),act:alt>w[0]?1:0}}

function extend(w,m){return w.map((x,i)=>x*m[i])}

function oracle(w,table,costs,D,L,h,memo){const key=h+":"+w.join(",");if(memo.has(key))return memo.get(key);const base=terminal(w,L);let best={loss:base.v*D**h,action:-1};if(h)for(let j=0;j<table.length;j++){const v=costs[j]*sum(w)*D**h+sum(table[j].rows.map(m=>oracle(extend(w,m),table,costs,D,L,h-1,memo).loss));if(v<best.loss)best={loss:v,action:j}}memo.set(key,best);return best}

function greedy(w,table,costs,D,L,h){if(!h)return -1;let best=terminal(w,L).v*D,a=-1;for(let j=0;j<table.length;j++){const v=costs[j]*sum(w)*D+sum(table[j].rows.map(m=>terminal(extend(w,m),L).v));if(v<best){best=v;a=j}}return a}

function evalPolicy(w,table,costs,D,L,h,policy){const a=policy(w,h);if(!h||a<0)return terminal(w,L).v*D**h;return costs[a]*sum(w)*D**h+sum(table[a].rows.map(m=>evalPolicy(extend(w,m),table,costs,D,L,h-1,policy)))}

function fixedSequence(w,table,costs,D,L,h,order){if(!h||!order.length)return terminal(w,L).v*D**h;const j=order[0];return costs[j]*sum(w)*D**h+sum(table[j].rows.map(m=>fixedSequence(extend(w,m),table,costs,D,L,h-1,order.slice(1))))}

function auditIndependent(w,table,costs,D,L){const root=terminal(w,L).v*D**2;let best=root,branchChecks=0;for(let j=0;j<table.length;j++){let v=costs[j]*sum(w)*D**2;for(const m of table[j].rows){const z=extend(w,m);let b=terminal(z,L).v*D;for(let k=0;k<table.length;k++){const u=costs[k]*sum(z)*D+sum(table[k].rows.map(p=>terminal(extend(z,p),L).v));b=Math.min(b,u);branchChecks++}v+=b}best=Math.min(best,v)}return {best,branchChecks}}

function campaign(){const n=3,D=16,h=2,probes=seq(7).map(i=>i+1),families=[[1,2,4],[3,5,6],[7],[1,3,7],[3,6],[1,2,3,4,5,6,7]],costsets=[[1,1,2,1,2,2,3],[1,1,3,1,3,3,6],[2,2,3,2,3,3,4]],losses=[8,16,32,64];let cases=0,strictGreedy=0,strictFixed=0,branchChecks=0,firstFull=0,firstStop=0;const totals={blind:0,greedy:0,fixed:0,adaptive:0};const examples=[];for(const T of families){const table=probeTable(n,T,probes);for(const costs of costsets)for(const L of losses)for(const prior of [1,2,4]){const w=[prior*T.length,...T.map(()=>1)],memo=new Map(),o=oracle(w,table,costs,D,L,h,memo),a=auditIndependent(w,table,costs,D,L);check(o.loss===a.best,"independent depth two oracle");branchChecks+=a.branchChecks;const g=evalPolicy(w,table,costs,D,L,h,(z,k)=>greedy(z,table,costs,D,L,k));const blind=terminal(w,L).v*D**h;let fixed=blind;for(let j=0;j<probes.length;j++){fixed=Math.min(fixed,fixedSequence(w,table,costs,D,L,h,[j]));for(let k=0;k<probes.length;k++)fixed=Math.min(fixed,fixedSequence(w,table,costs,D,L,h,[j,k]))}check(o.loss<=g&&o.loss<=fixed&&o.loss<=blind,"dominance");if(o.loss<g)strictGreedy++;if(o.loss<fixed)strictFixed++;if(o.action===6)firstFull++;if(o.action===-1)firstStop++;const denom=sum(w)*D**h,metrics={blind:blind/denom,greedy:g/denom,fixed:fixed/denom,adaptive:o.loss/denom};for(const k of Object.keys(totals))totals[k]+=metrics[k];if(o.loss<g&&examples.length<5)examples.push({targets:T,costs,L,w,firstProbe:o.action<0?null:probes[o.action],metrics});cases++}}return {cases,branchChecks,strictGreedy,strictFixed,firstFull,firstStop,mean:Object.fromEntries(Object.entries(totals).map(([k,v])=>[k,Number((v/cases).toFixed(6))])),examples}}

export {masses,probeTable,oracle,exactCertificates,campaign};
if(process.argv.includes('--check')){const actual={marginal:exactMarginals(),certificates:exactCertificates(),adaptive:campaign()};const saved=JSON.parse(readFileSync(new URL('./report.json',import.meta.url),'utf8'));check(JSON.stringify(actual)===JSON.stringify(saved),'receipt mismatch');console.log(JSON.stringify(actual,null,2));}
