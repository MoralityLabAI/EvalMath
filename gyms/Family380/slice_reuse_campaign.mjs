// Exact public reuse, elimination, ordering and cap-propagation campaign.
import {fastEnvelope380} from './envelope_graph.mjs';
import {sliceBisection380} from './slice_bisection.mjs';
import {reuse380} from './slice_reuse.mjs';
const reuseCampaign=function reuseCampaign(GF,SF,UF,mode="all"){
 const G=GF(),S=SF(),U=UF(G,S),check=(v,m)=>{if(!v)throw Error(m)};
 const out={scope:"exact public deterministic slice-reuse ablations; no independent model roots or paid calls"};
 if(mode==="all"||mode==="dominance"){
  let seed=38009;const rnd=m=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return(seed>>>8)%m};
  let tests=0,cert=0,counter=0,maxNodes=0,capUnknown=0,sweepChecks=0,sweepExact=0;
  const surplus=(a,j,q)=>q.denominator*a[j]-BigInt(j&1?1:-1)*q.numerators[j>>1];
  function fails(a,q,focus){let t=0n;for(let j=0;j<a.length;j++)if(a[j]!==null&&focus.includes(j>>1)){let d=surplus(a,j,q);if(d>t)t=d}return a.some((v,j)=>v!==null&&!focus.includes(j>>1)&&surplus(a,j,q)>t)}
  for(let [N,R] of [[1,2n],[2,1n],[3,1n]]){let H=S.hs(N,R);for(let i=0;i<64;i++){
   let tr=[],M=H;for(let k=0;k<i%4;k++){let q={numerators:Array.from({length:N},()=>BigInt(rnd(9)-4)),denominator:BigInt(1+rnd(5)),label:Array.from({length:N},()=>rnd(2)?1:-1)};tr.push(q);M=M.filter(h=>S.compatible(h,q,q.label))}
   let q={numerators:Array.from({length:N},()=>BigInt(rnd(11)-5)),denominator:BigInt(1+rnd(6))},focus=Array.from({length:N},(_,j)=>j).filter(()=>rnd(2)),a=G.solve(N,R,tr).a,r=G.dominance(N,R,tr,q,focus,{envelope:a});
   let explicit=Array(2*N).fill(null);for(const h of M)explicit=G.join(explicit,h);check(G.eq(a,explicit),"graph envelope parity");
   for(const passes of [0,1,2,4]){let p=G.capSweeps(N,R,tr,null,{passes});check(G.le(a,p.a)&&(!p.exact||G.eq(a,p.a)),"sound bounded cap");sweepChecks++;if(p.exact)sweepExact++}
   let b=M.some(h=>fails(h,q,focus));check(r.status===(b?"counterexample":"certified"),"dominance mismatch");
   if(b){check(tr.every(t=>S.compatible(r.witness,t,t.label))&&fails(r.witness,q,focus),"bad witness");counter++}else cert++;
   let limited=G.dominance(N,R,tr,q,focus,{envelope:a,nodeCap:1});check(limited.status==="unknown"||limited.status===r.status,"cap unsound");if(limited.status==="unknown")capUnknown++;
   maxNodes=Math.max(maxNodes,r.stats.nodes);tests++;
  }}
  out.dominance={tests,cert,counter,maxNodes,capUnknown,sweepChecks,sweepExact};
 }
 if(mode==="all"||mode==="small"){
  const arms=[{name:"slice"},{name:"reuse_only",reuse:true,blocks:false,order:"reverse"},{name:"block_only",reuse:false,blocks:true,order:"reverse"},{name:"joint_reverse",reuse:true,blocks:true,order:"reverse"},{name:"joint_max",reuse:true,blocks:true,order:"max_conflict"},{name:"joint_min",reuse:true,blocks:true,order:"min_conflict"}];
  let rows=[];for(let [N,R] of [[2,1n],[2,2n],[3,1n]])for(let adv of ["max_survivors","positive_preference","seeded_legal"])for(let arm of arms)rows.push(U.replay(N,R,adv,arm));
  const aggregate=arms.map(arm=>{let a=rows.filter(r=>r.arm===arm.name);return {arm:arm.name,runs:a.length,valid:a.filter(r=>r.valid).length,queries:a.reduce((s,r)=>s+r.stats.queries,0),graph_nodes:a.reduce((s,r)=>s+(r.stats.envelope_nodes??0)+(r.stats.dominance_nodes??0),0),cap_row_checks:a.reduce((s,r)=>s+(r.stats.cap_row_checks??0),0),envelope_caps:a.reduce((s,r)=>s+(r.stats.envelope_caps??0),0)}});
  out.small={rows,aggregate};
 }
 if(mode==="all"||mode==="warm"){
  // Freeze exact previously selected asymmetric public fixtures.
  const histories=[
   {numerators:[-2n,-2n,-1n],denominator:2n,label:[-1,1,-1]},
   {numerators:[-2n,2n,0n],denominator:2n,label:[-1,-1,-1]},
   {numerators:[-2n,-1n,-1n],denominator:2n,label:[-1,1,-1]}];
  let rows=[];for(let j=0;j<histories.length;j++){let tr=[histories[j]],a=G.solve(3,1n,tr).a,C=[0,1,2].map(i=>a[2*i]===null||a[2*i+1]===null?0n:a[2*i]+a[2*i+1]);for(let adv of ["max_survivors","seeded_legal"])for(let order of ["reverse","max_conflict","min_conflict"])rows.push({fixture:j,conflict:C,...U.replay(3,1n,adv,{name:order,reuse:true,blocks:true,order,initialTrace:tr})})}
  out.warm={histories,rows,aggregate:["reverse","max_conflict","min_conflict"].map(arm=>({arm,queries:rows.filter(r=>r.arm===arm).reduce((s,r)=>s+r.stats.queries,0),valid:rows.filter(r=>r.arm===arm&&r.valid).length}))};
 }
 if(mode==="all"||mode==="wide"){
  let rows=[];for(const R of [1024n,10n**30n]){const base=S.solve(2,R,()=>[1,1]);for(const sweeps of [0,4]){
   const u=U.solve(2,R,()=>[1,1],{nodeCap:1000,sweeps}),h=[null,R,null,R];
   check(u.price.every(x=>x===R)&&u.trace.every(q=>S.compatible(h,q,q.label)),"wide validity");
   const p=G.capSweeps(2,R,u.trace,null,{passes:4});check(p.a.every((v,j)=>v===null||BigInt(j&1?1:-1)*u.price[j>>1]>=v),"independent terminal upper bound");
   rows.push({R,sweeps,baseline_queries:base.stats.queries,adapted_queries:u.stats.queries,stats:u.stats,independent_cap:p});
  }}
  const limited=U.replay(2,1n,"max_survivors",{name:"capped",reuse:true,blocks:true,order:"max_conflict",nodeCap:1,sweeps:0});
  out.wide={rows,limited};
 }
 return G.serialize(out);
};
const mode=process.argv[2]??'all';
if(!['all','dominance','small','warm','wide'].includes(mode))throw Error('unknown mode');
console.log(JSON.stringify(reuseCampaign(fastEnvelope380,sliceBisection380,reuse380,mode),null,2));
