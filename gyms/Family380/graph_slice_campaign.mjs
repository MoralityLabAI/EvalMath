// Reproducible graph envelope and rational slice-bisection audit. Node >=18.
import {envelope380} from './envelope.mjs';
import {fastEnvelope380} from './envelope_graph.mjs';
import {sliceBisection380} from './slice_bisection.mjs';
const graphSliceCampaign=function graphSliceCampaign(EF,GF,SF){
 const E=EF(),F=GF(),S=SF(),check=(v,m)=>{if(!v)throw Error(m)};
 let tests=0,full=0,nodes=0,maxNodes=0,wide=[],seed=38007;
 const rnd=m=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return(seed>>>8)%m};
 function parity(N,R,tr,H,fullCheck=false){
   let a=F.solve(N,R,tr),b=E.envelope(N,R,tr);check(F.eq(a.a,b.a),"descent parity");E.compareExplicit(N,R,tr,a.a,H);
   if(fullCheck){let c=F.fullWitnesses(N,R,tr);check(F.eq(a.a,c.a),"full witness parity");full++}
   tests++;nodes+=a.stats.nodes;maxNodes=Math.max(maxNodes,a.stats.nodes)
 }
 for(let R of [1n,2n]){let H=E.hypotheses(1,R),Q=[];for(let p=-2n*R;p<=2n*R;p++)for(let z of [-1,1])Q.push({price2:[p],label:[z]});for(let a of Q)for(let b of Q)parity(1,R,[a,b],H,true)}
 for(let [N,R] of [[2,1n],[2,2n],[3,1n]]){let H=E.hypotheses(N,R);for(let k=0;k<24;k++){let tr=[];for(let j=0;j<4;j++){tr.push({price2:Array.from({length:N},()=>BigInt(rnd(4*Number(R)+1)-2*Number(R))),label:Array.from({length:N},()=>rnd(2)?1:-1)});parity(N,R,tr,H,j<=2)}}}
 for(let R of [1n,1024n,10n**30n,10n**100n]){
  let tr=[{price2:[0n],label:[1]},{price2:[0n],label:[-1]}],q=F.solve(1,R,tr);
  check(F.eq(q.a,[-1n,-1n]),"wide cycle witness");wide.push({R,range_bits:R.toString(2).length,naive_passes:R+2n,fast:q.stats,envelope:q.a})
 }
 const R=10n**30n,tr=[{price2:[4n*R,0n],label:[1,1]},{price2:[-4n*R,0n],label:[-1,1]}];
 let q=F.solve(2,R,tr),b=F.fullWitnesses(2,R,tr);check(F.eq(q.a,b.a),"wide full branch parity");wide.push({R,fixture:"absence and extreme prices",envelope:q.a,fast:q.stats});
 let rationalChecks=0,rationalFull=0;
 for(let [N,R] of [[1,2n],[2,1n],[3,1n]]){const H=S.hs(N,R);for(let k=0;k<12;k++){let tr=[],M=H;for(let t=0;t<4;t++){
   let D=[1n,2n,3n,4n,8n][rnd(5)],q={numerators:Array.from({length:N},()=>BigInt(rnd(17)-8)),denominator:D,label:Array.from({length:N},()=>rnd(2)?1:-1)};tr.push(q);
   M=M.filter(h=>S.compatible(h,q,q.label));
   let a=Array(2*N).fill(null);for(let h of M)a=F.join(a,h);
   let out=F.solve(N,R,tr);check(F.eq(out.a,a),"rational graph parity");rationalChecks++;
   if(t<=2){check(F.eq(F.fullWitnesses(N,R,tr).a,a),"rational full witness parity");rationalFull++}
 }}}
 let exhaustive=[1n,2n,4n,8n].map(R=>S.exhaustive1(R)),samples=[],slicePrefixChecks=0;
 for(let [N,R] of [[1,16n],[2,1n],[2,2n],[3,1n]])for(let p of ["max_survivors","positive_preference","seeded_legal"]){
  let r=S.replay(N,R,p),H=S.hs(N,R),M=H;
  for(let k=0;k<Math.min(r.trace.length,5);k++){let q=r.trace[k];M=M.filter(h=>S.compatible(h,q,q.label));let a=Array(2*N).fill(null);for(let h of M)a=F.join(a,h);check(F.eq(F.solve(N,R,r.trace.slice(0,k+1)).a,a),"slice prefix graph parity");slicePrefixChecks++}
  samples.push(r)
 }
 let large=[];
 for(let [N,R] of [[1,1024n],[1,10n**30n],[1,10n**100n],[2,1024n],[2,10n**30n]]){
  let atCorner=false,last=null,q=S.solve(N,R,p=>{last=p;if(p.numerators.every(x=>x===p.denominator*R))atCorner=true;return Array(N).fill(1)});
  check(q.price.every(x=>x===R)&&atCorner,"positive endpoint certificate query");
  // At the all-R corner, all positive-slot surpluses are <=0.
  // A + label on every coordinate excludes every negative slot with
  // nonnegative maximal surplus, so this single observation suffices.
  let corner={numerators:Array(N).fill(R),denominator:1n,label:Array(N).fill(1)};
  let env=F.solve(N,R,[corner]);let c=E.certificate(env.a);check(c.feasible&&env.a.every((v,j)=>v===null||BigInt(j&1?1:-1)*R>=v),"wide corner graph certificate");
  large.push({N,R,...q,corner_verified:true,corner_envelope:env.a})
 }
 return F.serialize({scope:"Exact finite graph/exhaustive parity and fixed-dimension slice algorithm; no variable-dimension polynomial claim; deterministic legal oracle fixtures",graph:{tests,full_witness_checks:full,mean_nodes:nodes/tests,maxNodes,wide,rationalChecks,rationalFull,slicePrefixChecks},slice:{exhaustive,samples:samples.map(({trace,...r})=>r),large}})
};
console.log(JSON.stringify(graphSliceCampaign(envelope380,fastEnvelope380,sliceBisection380),null,2));
