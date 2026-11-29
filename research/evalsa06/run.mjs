// EVALSA-06 exact certified reasoning reference. Node >=20.
import {readFileSync} from 'node:fs';
function seq(n){return Array.from({length:n},(_,i)=>i)}

function check(b,m){if(!b)throw Error(m)}

function pop(m){let n=0;for(;m;m&=m-1)n++;return n}

function subset(a,b){return (a&b)===a}

function cacheSweep(){let retention=0,reuse=0,order=0,strict=0,noops=0;for(let K=1;K<16;K++)for(let C=1;C<16;C++)if(subset(K,C))for(let P=0;P<16;P++)if(subset(K,P)){const next=C&P;check(subset(K,next)&&subset(next,C),"sound meet");retention++;if(next===C)noops++;else{check(pop(C)-pop(next)>=1&&pop(next)>=1,"strict potential");strict++}for(let K2=1;K2<16;K2++)if(subset(K2,K)){check(subset(K2,P),"strengthening cache");reuse++}for(let Q=0;Q<16;Q++)if(subset(K,Q)){check(((C&P)&Q)===((C&Q)&P),"fixed sound meet order");order++}}return {retention,reuse,order,strict,noops,rejectionWitness:{context:3,stronger:1,claim:1},unsafeCrossContext:{context:1,other:2,claim:1}}}

function cover(sets,costs){const target=sets.reduce((a,b)=>a|b,0);let best=Infinity,mask=0;for(let m=1;m<2**sets.length;m++){let u=0,c=0;for(let j=0;j<sets.length;j++)if(m&(1<<j)){u|=sets[j];c+=costs[j]}if(u===target&&c<best){best=c;mask=m}}let remain=target,g=0,chosen=[];while(remain){let j=-1,b=0;for(let i=0;i<sets.length;i++){const a=pop(sets[i]&remain);if(a>0&&(j<0||a*costs[j]>b*costs[i])){j=i;b=a}}check(j>=0,"greedy cover");remain&=~sets[j];g+=costs[j];chosen.push(j)}check(best<=g,"cover optimal");return {target,best,mask,greedy:g,chosen}}

function coverSweep(){let cases=0,strict=0,maxGap=0,witness=null;for(let a=1;a<8;a++)for(let b=1;b<8;b++)for(let c=1;c<8;c++)for(const costs of [[1,1,1],[1,2,3],[3,2,1],[1,3,2]]){const sets=[a,b,c],r=cover(sets,costs);cases++;if(r.greedy>r.best)strict++;if(r.greedy-r.best>maxGap){maxGap=r.greedy-r.best;witness={sets,costs,...r}}}return {cases,strict,maxGap,witness}}

function actions(M,C,t,d){if(!d)return [];const a=[];for(let j=0;j<M.tests.length;j++){const P=M.tests[j].mask;if(M.tests[j].gate<=t&&(C&P)!==0&&(C&~P)!==0)a.push(j)}if(t<Math.max(...M.tests.map(x=>x.gate)))a.push(M.tests.length);return a}

function actionValue(M,C,t,d,j,V){const n=pop(C);if(j===M.tests.length)return V(C,t+1,d-1)-M.advance*n;const P=M.tests[j].mask;return V(C&P,t,d-1)+V(C&~P,t,d-1)-M.tests[j].cost*n}

function oracle(M){const memo=new Map();function f(C,t,d){if(!C)return {v:0,a:-1};const key=[C,t,d].join(":");if(memo.has(key))return memo.get(key);let v=M.reward,a=-1;for(const j of actions(M,C,t,d)){const u=actionValue(M,C,t,d,j,(S,s,k)=>f(S,s,k).v);if(u>v){v=u;a=j}}const r={v,a};memo.set(key,r);return r}return f}

function brute(M,X,t,d){if(!X.length)return 0;let v=M.reward;if(!d)return v;for(const p of M.tests){if(p.gate>t)continue;const y=X.filter(x=>p.mask&(1<<x)),z=X.filter(x=>!(p.mask&(1<<x)));if(!y.length||!z.length)continue;v=Math.max(v,brute(M,y,t,d-1)+brute(M,z,t,d-1)-p.cost*X.length)}if(t<Math.max(...M.tests.map(p=>p.gate)))v=Math.max(v,brute(M,X,t+1,d-1)-M.advance*X.length);return v}

function greedy(M,C,t,d){let best=M.reward,a=-1;for(const j of actions(M,C,t,d)){const v=actionValue(M,C,t,d,j,S=>S?M.reward:0);if(v>best){best=v;a=j}}return a}

function elimination(M,C,t,d){let best=-1,bNum=0,bDen=1;for(const j of actions(M,C,t,d)){if(j===M.tests.length)continue;const p=M.tests[j],num=pop(C&p.mask)*pop(C&~p.mask),den=p.cost;if(best<0||num*bDen>bNum*den){best=j;bNum=num;bDen=den}}if(best<0&&actions(M,C,t,d).includes(M.tests.length))return M.tests.length;return best}

function prepare(M,C,t,d){if(actions(M,C,t,d).includes(M.tests.length))return M.tests.length;return greedy(M,C,t,d)}

function policyStats(M,policy){let total=0,correct=0,visits=0,verify=0,cost=0,strict=0;for(let x=0;x<M.n;x++){let C=(1<<M.n)-1,t=0,d=M.H,c=0,steps=0;while(d){const a=policy(C,t,d);if(a<0)break;check(actions(M,C,t,d).includes(a),"legal action");if(a===M.tests.length){t++;visits++;c+=M.advance}else{const p=M.tests[a];const next=(p.mask&(1<<x))?C&p.mask:C&~p.mask;check(next!==C&&subset(next,C)&&(next&(1<<x)),"truth and strict progress");C=next;c+=p.cost;verify++;strict++}d--;steps++}const guess=seq(M.n).find(y=>C&(1<<y));const ok=guess===x?1:0;correct+=ok;cost+=c;total+=M.reward*ok-c;check(pop(C)>=1,"nonempty");check(steps<=M.H,"horizon")}return {total,correct,visits,verify,cost,strict}}

function model(n,H,reward,advance,tests){return {n,H,reward,advance,tests}}

function campaign(){let cases=0,oracleChecks=0,strictGreedy=0,strictElim=0,strictPrepare=0,delayedFirst=0;const totals=Object.fromEntries(["oracle","greedy","elimination","prepare","blind"].map(k=>[k,{total:0,correct:0,visits:0,verify:0,cost:0,strict:0}]));for(const a of [1,3,5,7,9,11,13])for(const b of [1,3,5,7,9,11,13])for(const c of [1,3,5,7,9,11,13])for(const gate of [1,2])for(const H of [2,3,4])for(const [R,ac,vc] of [[12,1,[1,1,1]],[24,2,[2,3,1]]]){const M=model(4,H,R,ac,[{mask:a,gate:0,cost:vc[0]},{mask:b,gate:0,cost:vc[1]},{mask:c,gate,cost:vc[2]}]);const f=oracle(M),root=f(15,0,H);check(root.v===brute(M,seq(4),0,H),"independent oracle");oracleChecks++;const pols={oracle:(C,t,d)=>f(C,t,d).a,greedy:(C,t,d)=>greedy(M,C,t,d),elimination:(C,t,d)=>elimination(M,C,t,d),prepare:(C,t,d)=>prepare(M,C,t,d),blind:()=>-1};const res=Object.fromEntries(Object.entries(pols).map(([k,p])=>[k,policyStats(M,p)]));check(root.v===res.oracle.total,"oracle direct rollout");for(const k of Object.keys(res)){check(root.v>=res[k].total,"dominance");for(const m of Object.keys(totals[k]))totals[k][m]+=res[k][m]}if(root.v>res.greedy.total)strictGreedy++;if(root.v>res.elimination.total)strictElim++;if(root.v>res.prepare.total)strictPrepare++;if(root.a===M.tests.length)delayedFirst++;cases++}const means=Object.fromEntries(Object.entries(totals).map(([k,r])=>[k,Object.fromEntries(Object.entries(r).map(([m,v])=>[m,Number((v/(cases*4)).toFixed(6))]))]));const witness=model(4,4,24,1,[{mask:3,gate:2,cost:1},{mask:5,gate:2,cost:1}]),f=oracle(witness),root=f(15,0,4);const w={oracle:policyStats(witness,(C,t,d)=>f(C,t,d).a),greedy:policyStats(witness,(C,t,d)=>greedy(witness,C,t,d)),first:root.a};check(root.a===2&&w.oracle.total===80&&w.greedy.total===24,"plateau witness");return {cases,oracleChecks,roots:cases*4,strictGreedy,strictElim,strictPrepare,delayedFirst,means,plateau:{model:witness,...w}}}

function potentialSweep(){let splits=0,paths=0;for(let C=1;C<256;C++)for(let P=0;P<256;P++){const A=C&P,B=C&~P,n=pop(C),a=pop(A),b=pop(B);check(a+b===n,"partition");if(a&&b){check(n*n-a*a-b*b===2*a*b,"expected eliminated numerator");splits++}}for(let x=0;x<3;x++)for(let a=0;a<8;a++)for(let b=0;b<8;b++)for(let c=0;c<8;c++){const ps=[a,b,c].map(p=>p|(1<<x));let C=7,k=0,removed=0;for(const P of ps){const next=C&P;removed+=pop(C)-pop(next);if(next!==C)k++;C=next;check(C&(1<<x),"truth")}check(removed===3-pop(C)&&k<=2&&k<=removed,"telescoping");paths++}return {splits,paths}}

export {oracle,brute,cover,policyStats,campaign};
if(process.argv.includes('--check')){const actual={cache:cacheSweep(),potential:potentialSweep(),cover:coverSweep(),planning:campaign()};const expected=JSON.parse(readFileSync(new URL('./report.json',import.meta.url),'utf8'));check(JSON.stringify(actual)===JSON.stringify(expected),'receipt mismatch');console.log(JSON.stringify(actual,null,2));}
