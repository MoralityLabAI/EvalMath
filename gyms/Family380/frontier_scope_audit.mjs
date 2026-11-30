// Cross-scope frontier projection and selective repair: exact public audit. Node >=18.
import {fastEnvelope380} from './envelope_graph.mjs';
import {sliceBisection380} from './slice_bisection.mjs';
const scopeAudit=function scopeAudit(G,S){
 const ck=(v,m)=>{if(!v)throw Error(m)},max=(a,b)=>a>b?a:b;
 function rng(seed){let s=seed>>>0;return m=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return(s>>>8)%m}}
 function covers(a,b){return a.slot===b.slot&&a.demand>=b.demand&&a.relative.length===b.relative.length&&a.relative.every(([i,v],k)=>i===b.relative[k][0]&&(v===null||b.relative[k][1]!==null&&v<=b.relative[k][1]))}
 const same=(a,b)=>a.records.every(x=>b.records.some(y=>covers(y,x)))&&b.records.every(x=>a.records.some(y=>covers(y,x)));
 const bytes=f=>JSON.stringify({status:f.status,N:f.N,R:f.R,focus:f.focus,history:f.history,records:f.records},(_,v)=>typeof v==="bigint"?v.toString():v).length;
 let rows=[],counts={histories:0,transitions:0,point_checks:0,witness_checks:0,zero_node:0,universal_to_scoped_zero:0,cap_unknown:0,cap_complete:0,scope_rejects:0,cold_nodes:0,repair_nodes:0,cold_relaxations:0,repair_relaxations:0,suffix_checks:0,comparison_checks:0,scope_covered_anchors:0,scope_incompatible_anchors:0};
 for(const [N,R] of [[2,1n],[2,2n],[3,1n]]){
  const H=S.hs(N,R);
  for(let t=0;t<12;t++){
   const r=rng(38015000+N*1000+Number(R)*100+t),F=[0],F2=[1],F3=[0,1],scopes=[null,F,F3,F2,[],null];
   let trace=[],M=H,p=G.anchorFrontier(N,R,trace),prev=null;counts.histories++;
   for(let k=1;k<scopes.length;k++){
    let focus=scopes[k],append=k%2===0;
    if(append){let q={numerators:Array.from({length:N},()=>BigInt(r(11)-5)),denominator:BigInt(1+r(4)),label:Array.from({length:N},()=>r(2)?1:-1)};trace.push(q);M=M.filter(h=>S.compatible(h,q,q.label))}
    let cold=G.anchorFrontier(N,R,trace,{focus}),newF=G.anchorFrontier(N,R,trace,{focus,prior:p,allowScopeChange:true});
    ck(cold.status==="complete"&&newF.status==="complete"&&same(cold,newF),"cross scope frontier mismatch");
    counts.transitions++;counts.cold_nodes+=cold.stats.nodes;counts.repair_nodes+=newF.stats.nodes;counts.cold_relaxations+=cold.stats.relaxations;counts.repair_relaxations+=newF.stats.relaxations;
    for(let z of ["suffix_checks","comparison_checks","scope_covered_anchors","scope_incompatible_anchors"])counts[z]+=newF.stats[z];
    if(newF.stats.nodes===0)counts.zero_node++;
    if(prev===null&&focus!==null&&!append){ck(newF.stats.nodes===0,"pure universal projection rebuilt");counts.universal_to_scoped_zero++}
    for(let record of newF.records){ck(trace.every(q=>S.compatible(record.witness,q,q.label)),"witness invalid");counts.witness_checks++}
    for(let j=0;j<8;j++){
     let q={numerators:Array.from({length:N},()=>BigInt(r(13)-6)),denominator:BigInt(1+r(4))},F=focus??Array.from({length:N},(_,i)=>i).filter(()=>r(2));
     let expected=M.some(h=>{let d=h.map((a,i)=>a===null?null:q.denominator*a-BigInt(i&1?1:-1)*q.numerators[i>>1]),top=0n;for(let i=0;i<d.length;i++)if(d[i]!==null&&F.includes(i>>1))top=max(top,d[i]);return d.some((v,i)=>v!==null&&!F.includes(i>>1)&&v>top)});
     ck(G.frontierPoint(newF,q,F).status===(expected?"counterexample":"certified"),"cross scope point parity");counts.point_checks++;
    }
    let cap=G.anchorFrontier(N,R,trace,{focus,prior:p,allowScopeChange:true,nodeCap:1});
    if(cap.status==="unknown")counts.cap_unknown++;else{counts.cap_complete++;ck(same(cap,cold),"cross scope cap parity")}
    let rejected=false;try{G.anchorFrontier(N,R,trace,{focus,prior:p})}catch(e){rejected=String(e).includes("focus mismatch")}ck(rejected,"scope change accepted without opt-in");counts.scope_rejects++;
    rows.push({N,R,from:prev,to:focus,append,cold:cold.stats.nodes,repair:newF.stats.nodes,prior_bytes:bytes(p),new_bytes:bytes(newF),cold_bytes:bytes(cold),clean:newF.stats.clean_anchors,dirty:newF.stats.dirty_anchors});
    p=newF;prev=focus
   }
  }
 }
 const byTransition=Array.from({length:5},(_,k)=>{let x=rows.filter((r,i)=>i%5===k);return {from:x[0].from,to:x[0].to,append:x[0].append,cold:x.reduce((s,r)=>s+r.cold,0),repair:x.reduce((s,r)=>s+r.repair,0),zero:x.filter(r=>r.repair===0).length,prior_bytes:x.reduce((s,r)=>s+r.prior_bytes,0),new_bytes:x.reduce((s,r)=>s+r.new_bytes,0)}});
 return G.serialize({scope:"exact cross-scope projection and selective repair; public finite fixtures",counts,byTransition,rows})
};
console.log(JSON.stringify(scopeAudit(fastEnvelope380(),sliceBisection380()),null,2));
