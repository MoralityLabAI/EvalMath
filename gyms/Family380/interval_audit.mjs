// Exhaustive tiny-hypothesis audit of interval dominance and capped semantics.
export const intervalAudit=function intervalAudit(G,S){
 const ck=(v,m)=>{if(!v)throw Error(m)};
 let seed=38011;const rnd=m=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return(seed>>>8)%m};
 const contains=(ranges,k)=>ranges.some(([l,u])=>l<=k&&k<=u);
 function fails(h,p,D,f,k,slot=null){
  let d=h.map((a,j)=>a===null?null:D*a-BigInt(j&1?1:-1)*(j>>1===f?k:p[j>>1]));
  let t=0n;for(let j of [2*f,2*f+1])if(d[j]!==null&&d[j]>t)t=d[j];
  return slot===null?d.some((v,j)=>j>>1!==f&&v!==null&&v>t):d[slot]!==null&&d[slot]>t
 }
 let cases=0,points=0,unsafe=0,safe=0,mixed=0,disconnected=0,unknown=0,maxNodes=0,anchorRelax=0,pointNodes=0,intervalNodes=0,witnessChecks=0,interiorHole=null;
 for(let [N,R] of [[2,1n],[2,2n],[3,1n]]){const H=S.hs(N,R);for(let t=0;t<80;t++){
   let tr=[],M=H;for(let j=0;j<t%5;j++){let q={numerators:Array.from({length:N},()=>BigInt(rnd(13)-6)),denominator:BigInt(1+rnd(4)),label:Array.from({length:N},()=>rnd(2)?1:-1)};tr.push(q);M=M.filter(h=>S.compatible(h,q,q.label))}
   let D=BigInt(1+rnd(4)),p=Array.from({length:N},()=>BigInt(rnd(11)-5)),f=rnd(N),lo=-D*R-1n,hi=D*R+1n,q={numerators:p,denominator:D};
   let a=G.solve(N,R,tr).a,r=G.sliceIntervals(N,R,tr,q,f,lo,hi,{envelope:a});ck(r.status==="complete","unexpected cap");
   cases++;intervalNodes+=r.stats.nodes;anchorRelax+=r.stats.anchor_relaxations;maxNodes=Math.max(maxNodes,r.stats.nodes);
   if(r.safe.length&&r.unsafe.length)mixed++;if(r.safe.length>1){disconnected++;if(!interiorHole)interiorHole={N,R,trace:tr,q,focus:f,lo,hi,safe:r.safe,unsafe:r.unsafe,witnesses:r.witnesses}}
   for(let k=lo;k<=hi;k++){
    let expected=M.some(h=>fails(h,p,D,f,k));ck(contains(r.unsafe,k)===expected&&contains(r.safe,k)===!expected,"interval explicit parity");
    let pp=p.slice();pp[f]=k;let z=G.dominance(N,R,tr,{numerators:pp,denominator:D},[f],{envelope:a});ck(z.status===(expected?"counterexample":"certified"),"point parity");
    pointNodes+=z.stats.nodes;points++;if(expected)unsafe++;else safe++;
   }
   for(let w of r.witnesses){ck(tr.every(t=>S.compatible(w.witness,t,t.label)),"invalid interval witness");for(let k=w.lo;k<=w.hi;k++){ck(fails(w.witness,p,D,f,k,w.slot),"witness interval failure");witnessChecks++}}
   let lim=G.sliceIntervals(N,R,tr,q,f,lo,hi,{envelope:a,nodeCap:1});
   if(lim.status==="unknown"){unknown++;ck(!lim.safe.length,"unknown leaked safe interval")}else ck(JSON.stringify(G.serialize(lim.safe))===JSON.stringify(G.serialize(r.safe)),"cap parity");
 }}
 // Fixed explicit counterexample to checking only the two endpoints.
 // Actual transcript with focus 0 and nuisance 1; find a bounded unsafe
 // interior by systematic search if the random sample did not find one.
 return G.serialize({cases,points,unsafe,safe,mixed,disconnected,unknown,maxNodes,anchorRelax,pointNodes,intervalNodes,witnessChecks,interiorHole})
};
