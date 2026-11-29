// EVALSA-04B exact finite probe and polynomial geometry controls. Node >=20.
import {readFileSync} from 'node:fs';
function seq(n){return Array.from({length:n},(_,i)=>i)}

function check(x,m){if(!x)throw Error(m)}

function sum(a){return a.reduce((s,x)=>s+x,0)}

function leaf(A,w,a){return sum(A.map((v,i)=>w[i]*Math.max(0,a?-v:v)))}

function bayes(A,w){const s=leaf(A,w,0),c=leaf(A,w,1);return {loss:Math.min(s,c),act:c<s?1:0}}

function update(w,p,y,D){return w.map((v,i)=>v*(y?p.p[i]:D-p.p[i]))}

function bits(m){let k=0;while(m){k++;m&=m-1}return k}

function optimal(A,w,ps,m,D){const k=bits(m),scale=D**k,b=bayes(A,w);let best={loss:b.loss*scale,tree:{act:b.act}};for(let j=0;j<ps.length;j++)if(m&(1<<j)){const p=ps[j],rest=m^(1<<j),l=optimal(A,update(w,p,0,D),ps,rest,D),r=optimal(A,update(w,p,1,D),ps,rest,D),loss=p.cost*sum(w)*scale+l.loss+r.loss;if(loss<best.loss)best={loss,tree:{probe:j,zero:l.tree,one:r.tree}}}return best}

function greedy(A,w,ps,m,D){const b=bayes(A,w);let best=-1,loss=b.loss*D;for(let j=0;j<ps.length;j++)if(m&(1<<j)){const p=ps[j],v=p.cost*sum(w)*D+bayes(A,update(w,p,0,D)).loss+bayes(A,update(w,p,1,D)).loss;if(v<loss){best=j;loss=v}}if(best<0)return {act:b.act};const p=ps[best],rest=m^(1<<best);return {probe:best,zero:greedy(A,update(w,p,0,D),ps,rest,D),one:greedy(A,update(w,p,1,D),ps,rest,D)}}

function fixed(A,w,ps,order,D){if(!order.length)return {act:bayes(A,w).act};const [j,...rest]=order,p=ps[j];return {probe:j,zero:fixed(A,update(w,p,0,D),ps,rest,D),one:fixed(A,update(w,p,1,D),ps,rest,D)}}

function allTrees(m,n){const out=[{act:0},{act:1}];for(let j=0;j<n;j++)if(m&(1<<j)){const ch=allTrees(m^(1<<j),n);for(const zero of ch)for(const one of ch)out.push({probe:j,zero,one})}return out}

function stateLoss(A,i,t,ps,D,k){if("act" in t)return D**k*Math.max(0,t.act?-A[i]:A[i]);const p=ps[t.probe],q=p.p[i];return p.cost*D**k+(D-q)*stateLoss(A,i,t.zero,ps,D,k-1)+q*stateLoss(A,i,t.one,ps,D,k-1)}

function treeLoss(A,w,t,ps,D,k){return sum(w.map((v,i)=>v*stateLoss(A,i,t,ps,D,k)))}

function stateStats(A,i,t,ps,D,k){if("act" in t)return {regret:D**k*Math.max(0,t.act?-A[i]:A[i]),cost:0,probes:0};const p=ps[t.probe],q=p.p[i],l=stateStats(A,i,t.zero,ps,D,k-1),r=stateStats(A,i,t.one,ps,D,k-1);return {regret:(D-q)*l.regret+q*r.regret,cost:p.cost*D**k+(D-q)*l.cost+q*r.cost,probes:D**k+(D-q)*l.probes+q*r.probes}}

function stats(A,w,t,ps,D,k){const denom=sum(w)*D**k,out={regret:0,cost:0,probes:0};for(let i=0;i<w.length;i++){const s=stateStats(A,i,t,ps,D,k);for(const j of Object.keys(out))out[j]+=w[i]*s[j]}return {loss:(out.regret+out.cost)/denom,regret:out.regret/denom,cost:out.cost/denom,probes:out.probes/denom}}

function groups(A,w,labels){return sum([...new Set(labels)].map(z=>bayes(A,w.map((v,i)=>labels[i]===z?v:0)).loss))}

function analyze(A,w,ps,D){const k=ps.length,m=(1<<k)-1,o=optimal(A,w,ps,m,D),trees={blind:{act:bayes(A,w).act},greedy:greedy(A,w,ps,m,D),optimal:o.tree,all:fixed(A,w,ps,seq(k),D)};check(treeLoss(A,w,o.tree,ps,D,k)===o.loss,"tree accounting");return {result:Object.fromEntries(Object.entries(trees).map(([key,t])=>[key,stats(A,w,t,ps,D,k)])),trees,scaledOpt:o.loss}}

function sweep(){const D=4,trees=allTrees(3,2),values=[-8,-4,0,4,8],weights=[[1,1,1,1],[1,2,3,4],[4,1,1,4]],noises=[[0,0],[1,1],[0,1]],costs=[[1,1],[0,1],[2,1]];let systems=0,treeChecks=0,aliasChecks=0,strictGreedy=0,strictAll=0,strictBlind=0,zeroDecisionFibers=0,refinementChecks=0;const mean=Object.fromEntries(["blind","greedy","optimal","all"].map(k=>[k,{loss:0,regret:0,cost:0,probes:0}]));for(const a of values)for(const b of values)for(const c of values)for(const d of values){const A=[a,b,c,d];for(const w of weights){const base=bayes(A,w).loss;check(2*base===sum(A.map((x,i)=>Math.abs(x)*w[i]))-Math.abs(sum(A.map((x,i)=>x*w[i]))),"alias identity");aliasChecks++;const mixed=A.some(x=>x>0)&&A.some(x=>x<0);check((base===0)===!mixed,"decision sufficiency");if(base===0)zeroDecisionFibers++;check(groups(A,w,[0,0,1,1])<=base&&groups(A,w,[0,1,2,3])===0,"refinement");refinementChecks++;for(const [n0,n1] of noises)for(const [c0,c1] of costs){const ps=[{p:[n0,n0,D-n0,D-n0],cost:c0},{p:[n1,D-n1,n1,D-n1],cost:c1}],r=analyze(A,w,ps,D);let brute=Infinity;for(const t of trees){brute=Math.min(brute,treeLoss(A,w,t,ps,D,2));treeChecks++}check(brute===r.scaledOpt,"tree enumeration");const g=treeLoss(A,w,r.trees.greedy,ps,D,2),all=treeLoss(A,w,r.trees.all,ps,D,2),bl=treeLoss(A,w,r.trees.blind,ps,D,2);check(r.scaledOpt<=g&&r.scaledOpt<=all&&r.scaledOpt<=bl,"optimal dominance");if(r.scaledOpt<g)strictGreedy++;if(r.scaledOpt<all)strictAll++;if(r.scaledOpt<bl)strictBlind++;for(const k of Object.keys(mean))for(const j of Object.keys(mean[k]))mean[k][j]+=r.result[k][j];systems++}}}for(const k of Object.keys(mean))for(const j of Object.keys(mean[k]))mean[k][j]=Number((mean[k][j]/systems).toFixed(6));const p=[{p:[0,0,4,4],cost:1},{p:[0,4,0,4],cost:1}],xor=analyze([-8,8,8,-8],[1,1,1,1],p,D),selective=analyze([8,8,8,-8],[1,1,1,1],p,D);check(xor.result.optimal.loss===2&&xor.result.greedy.loss===4,"xor");check(selective.result.optimal.loss===1.5&&selective.result.all.loss===2,"selective");return {systems,treesPerSystem:trees.length,treeChecks,aliasChecks,refinementChecks,zeroDecisionFibers,strictGreedy,strictAll,strictBlind,mean,xor,selective}}

function geometry(){let cases=0,certificates=0,actualCrossings=0,positiveBetaWithoutCross=0,zeroBetaBaseCross=0;for(let b=-3;b<=3;b++)for(let k=-4;k<=4;k++)for(let q=-2;q<=2;q++)for(let lam=0;lam<=2;lam++)for(const n of [1,2,4,8]){const base=b*64,linear=k*n*8,quadratic=q*n*n,plus=base+linear+quadratic,minus=base-linear+quadratic,g=lam*n*n;const cross=plus*minus<0,cert=Math.abs(linear)>Math.abs(base)+Math.abs(quadratic);if(cert){check(cross,"strict finite radius");certificates++}check(Math.abs(g)<=Math.abs(lam)*n*n,"observation bound");check(Math.abs(plus-base-linear)<=Math.abs(q)*n*n&&Math.abs(minus-base+linear)<=Math.abs(q)*n*n,"advantage bound");if(cross)actualCrossings++;if(k!==0&&!cross)positiveBetaWithoutCross++;if(k===0&&base*plus<0)zeroBetaBaseCross++;cases++}return {cases,certificates,actualCrossings,positiveBetaWithoutCross,zeroBetaBaseCross,witnesses:{crossing:{b:1,k:4,q:0,lambda:1,r:0.5,plus:3,minus:-1,observationBoth:0.25},positiveBetaNoCross:{b:3,k:1,q:0,r:0.5,plus:3.5,minus:2.5},zeroBetaNonlinear:{b:-1,k:0,q:2,r:1,base:-1,endpoint:1}}}}

export {bayes,optimal,greedy,analyze,sweep,geometry};
if(process.argv.includes('--check')){const r={probe:sweep(),geometry:geometry()};const saved=JSON.parse(readFileSync(new URL('./report.json',import.meta.url),'utf8'));check(JSON.stringify(r)===JSON.stringify(saved),'receipt mismatch');console.log(JSON.stringify(r,null,2));}
