// Exact public finite polyhedral-frontier audit.
export const polyhedralAudit=function polyhedralAudit(G,S){
 const check=(v,m)=>{if(!v)throw Error(m)};
 const max=(a,b)=>a>b?a:b;
 let seed=38012;const rnd=m=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return(seed>>>8)%m};
 const slot=(j,p)=>BigInt(j&1?1:-1)*p[j>>1];
 const bad=(h,q,F)=>{let t=0n;for(let j=0;j<h.length;j++)if(h[j]!==null&&F.includes(j>>1))t=max(t,q.denominator*h[j]-slot(j,q.numerators));return h.some((a,j)=>a!==null&&!F.includes(j>>1)&&q.denominator*a-slot(j,q.numerators)>t)};
 const contains=(b,x)=>x.every((v,k)=>b.lo[k]<=v&&v<=b.hi[k]);
 const counts={cases:0,point_checks:0,point_certified:0,point_unsafe:0,focus_specific_checks:0,block_checks:0,block_points:0,box_witness_checks:0,disjoint_safe_checks:0,transport_checks:0,transport_safe:0,stale_negative:0,frontier_witness_checks:0,frontier_nodes:0,pointwise_nodes:0,peak_records:0,max_records:0,max_safe_boxes:0,cap_unknown:0,cap_definite:0,box_cap_unknown:0,box_cap_definite:0};
 const cases=[];
 for(const [N,R] of [[2,1n],[2,2n],[3,1n]]){
  const H=S.hs(N,R);
  for(let t=0;t<32;t++){
   let tr=[],M=H;
   for(let i=0;i<t%5;i++){
    const q={numerators:Array.from({length:N},()=>BigInt(rnd(13)-6)),denominator:BigInt(1+rnd(4)),label:Array.from({length:N},()=>rnd(2)?1:-1)};
    tr.push(q);M=M.filter(h=>S.compatible(h,q,q.label))
   }
   const frontier=G.anchorFrontier(N,R,tr);check(frontier.status==="complete","unexpected cap");
   counts.cases++;counts.frontier_nodes+=frontier.stats.nodes;counts.peak_records=max(counts.peak_records,frontier.stats.peak_records);counts.max_records=max(counts.max_records,frontier.records.length);
   for(const r of frontier.records){
    check(tr.every(q=>S.compatible(r.witness,q,q.label))&&r.witness[r.slot]===r.demand,"invalid frontier witness");
    check(r.relative.every(([j,v])=>v===(r.witness[j]===null?null:r.witness[j]-r.demand)),"relative witness");counts.frontier_witness_checks++
   }
   const focus=Array.from({length:N-1},(_,i)=>i);
   const specific=G.anchorFrontier(N,R,tr,{focus});check(specific.status==="complete","specific frontier cap");
   for(let j=0;j<20;j++){
    let q={numerators:Array.from({length:N},()=>BigInt(rnd(15)-7)),denominator:BigInt(1+rnd(4))},F=Array.from({length:N},(_,i)=>i).filter(()=>rnd(2));
    let expected=M.some(h=>bad(h,q,F)),p=G.frontierPoint(frontier,q,F),p0=G.dominance(N,R,tr,q,F);
    check(p.status===(expected?"counterexample":"certified")&&p0.status===p.status,"frontier point mismatch");counts.point_checks++;counts.pointwise_nodes+=p0.stats.nodes;
    if(expected){counts.point_unsafe++;check(tr.every(t=>S.compatible(p.witness,t,t.label))&&bad(p.witness,q,F),"point witness")}else counts.point_certified++;
    check(G.frontierPoint(specific,q,focus).status===G.frontierPoint(frontier,q,focus).status,"specific mismatch");counts.focus_specific_checks++;
    const limited=G.anchorFrontier(N,R,tr,{nodeCap:1}),p1=G.frontierPoint(limited,q,F);
    if(p1.status==="unknown")counts.cap_unknown++;else{counts.cap_definite++;check(p1.status===p.status,"capped unsound")}
   }
   // Two different nuisance price vectors; same frontier, changing denominators.
   for(let t=0;t<2;t++){
    let q={numerators:Array.from({length:N},()=>BigInt(rnd(9)-4)),denominator:BigInt(1+t)},l=focus.map(()=>-2n),u=focus.map(()=>2n);
    let b=G.frontierBoxes(frontier,q,focus,l,u);check(b.status==="complete","box cap");counts.block_checks++;counts.max_safe_boxes=max(counts.max_safe_boxes,b.safe.length);
    for(let i=0;i<b.safe.length;i++)for(let j=0;j<i;j++){
     check(b.safe[i].lo.some((v,k)=>v>b.safe[j].hi[k]||b.safe[j].lo[k]>b.safe[i].hi[k]),"safe boxes overlap");counts.disjoint_safe_checks++
    }
    function walk(x){if(x.length<focus.length){for(let k=-2n;k<=2n;k++)walk(x.concat(k));return}
     let p=q.numerators.slice();focus.forEach((i,k)=>p[i]=x[k]);let Q={numerators:p,denominator:q.denominator},expected=M.some(h=>bad(h,Q,focus)),n=b.safe.filter(a=>contains(a,x)).length,unsafe=b.unsafe.filter(a=>contains(a,x));
     check(n===(expected?0:1)&&Boolean(unsafe.length)===expected,"box partition");counts.block_points++;
     for(let a of unsafe){check(bad(a.witness,Q,focus),"box witness");counts.box_witness_checks++}
    }walk([]);
    let c=G.frontierBoxes(frontier,q,focus,l,u,{boxCap:1});
    if(c.status==="unknown"){counts.box_cap_unknown++;check(!c.safe.length,"box cap safe leakage")}else{counts.box_cap_definite++;check(JSON.stringify(G.serialize(c.safe))===JSON.stringify(G.serialize(b.safe)),"box cap parity")}
   }
   // A prefix frontier is a sound positive certificate on a longer
   // transcript. Old negative witnesses may disappear.
   let next={numerators:Array.from({length:N},()=>BigInt(rnd(9)-4)),denominator:2n,label:Array.from({length:N},()=>rnd(2)?1:-1)},M2=M.filter(h=>S.compatible(h,next,next.label));
   for(let j=0;j<8;j++){
    let q={numerators:Array.from({length:N},()=>BigInt(rnd(9)-4)),denominator:2n},F=Array.from({length:N},(_,i)=>i).filter(()=>rnd(2)),p=G.frontierPoint(frontier,q,F),actual=M2.some(h=>bad(h,q,F));counts.transport_checks++;
    if(p.status==="certified"){check(!actual,"unsafe transported safe fact");counts.transport_safe++}else if(!actual)counts.stale_negative++;
   }
   cases.push({N,R,history:tr.length,survivors:M.length,records:frontier.records.length,nodes:frontier.stats.nodes,focus_specific_records:specific.records.length})
  }
 }
 return G.serialize({scope:"exact public finite audit; universal frontier, changing focus subsets/nuisance prices and rational denominators",counts,cases});
};
