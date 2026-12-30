// Incremental anchor frontier repair audit.
export const repairAudit=function repairAudit(G,S){
 const ck=(v,m)=>{if(!v)throw Error(m)},max=(a,b)=>a>b?a:b;
 let seed=38014;const rnd=m=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return(seed>>>8)%m};
 function covers(a,b){return a.slot===b.slot&&a.demand>=b.demand&&a.relative.length===b.relative.length&&a.relative.every(([i,v],k)=>i===b.relative[k][0]&&(v===null||b.relative[k][1]!==null&&v<=b.relative[k][1]))}
 const sameCover=(a,b)=>a.records.every(x=>b.records.some(y=>covers(y,x)))&&b.records.every(x=>a.records.some(y=>covers(y,x)));
 const counts={histories:0,repairs:0,cold_nodes:0,repair_nodes:0,cold_relaxations:0,repair_relaxations:0,clean_anchors:0,dirty_anchors:0,retained_records:0,stale_records:0,suffix_checks:0,zero_node_repairs:0,point_checks:0,record_checks:0,capped_unknown:0,capped_complete:0,prefix_rejects:0};
 for(const [N,R] of [[2,1n],[2,2n],[3,1n]]){
  const H=S.hs(N,R);
  for(let t=0;t<24;t++){
   let tr=[],M=H,focus=t%2===0?null:[0],p=G.anchorFrontier(N,R,tr,{focus});
   ck(p.status==="complete","initial cap");counts.histories++;
   for(let k=0;k<5;k++){
    let q=k===4?tr.at(-1):{numerators:Array.from({length:N},()=>BigInt(rnd(11)-5)),denominator:BigInt(1+rnd(4)),label:Array.from({length:N},()=>rnd(2)?1:-1)};
    tr.push(q);M=M.filter(h=>S.compatible(h,q,q.label));
    const cold=G.anchorFrontier(N,R,tr,{focus}),r=G.anchorFrontier(N,R,tr,{focus,prior:p});
    ck(cold.status==="complete"&&r.status==="complete"&&sameCover(cold,r),"repair frontier parity");
    counts.repairs++;counts.cold_nodes+=cold.stats.nodes;counts.repair_nodes+=r.stats.nodes;counts.cold_relaxations+=cold.stats.relaxations;counts.repair_relaxations+=r.stats.relaxations;
    for(let name of ["clean_anchors","dirty_anchors","retained_records","stale_records","suffix_checks"])counts[name]+=r.stats[name];
    if(r.stats.nodes===0)counts.zero_node_repairs++;
    if(k===4)ck(r.stats.nodes===0,"duplicate observation rebuilt");
    for(let w of r.records){ck(tr.every(t=>S.compatible(w.witness,t,t.label)),"invalid repaired record");counts.record_checks++}
    for(let i=0;i<5;i++){
     let Q={numerators:Array.from({length:N},()=>BigInt(rnd(13)-6)),denominator:BigInt(1+rnd(4))},F=focus??Array.from({length:N},(_,j)=>j).filter(()=>rnd(2));
     const expected=M.some(h=>{let top=0n;const d=h.map((v,j)=>v===null?null:Q.denominator*v-BigInt(j&1?1:-1)*Q.numerators[j>>1]);for(let j=0;j<d.length;j++)if(d[j]!==null&&F.includes(j>>1))top=max(top,d[j]);return d.some((v,j)=>v!==null&&!F.includes(j>>1)&&v>top)});
     ck(G.frontierPoint(r,Q,F).status===(expected?"counterexample":"certified"),"repaired point parity");counts.point_checks++
    }
    const cap=G.anchorFrontier(N,R,tr,{focus,prior:p,nodeCap:1});
    if(cap.status==="unknown")counts.capped_unknown++;else{counts.capped_complete++;ck(sameCover(cap,cold),"cap complete parity")}
    p=r;
   }
   let wrong=tr.map(q=>({...q,label:q.label.slice()}));wrong[0].label[0]*=-1;let rejected=false;try{G.anchorFrontier(N,R,wrong,{focus,prior:p})}catch(e){rejected=String(e).includes("prefix mismatch")}ck(rejected,"bad prior accepted");counts.prefix_rejects++;
  }
 }
 return {scope:"incremental exact frontier repair vs cold rebuild, including duplicate query and scoped/universal frontiers; public selected finite fixtures",counts}
};
