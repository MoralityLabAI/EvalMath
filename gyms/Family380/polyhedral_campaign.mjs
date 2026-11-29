// Reproducible polyhedral frontier campaign; exact public structural evidence.
import {fastEnvelope380} from './envelope_graph.mjs';
import {sliceBisection380} from './slice_bisection.mjs';
import {polyhedralAudit} from './polyhedral_audit.mjs';
import {structuredRegions} from './polyhedral_regions.mjs';
import {repairAudit} from './polyhedral_repair.mjs';
const transportAudit=function transportAudit(G,S){
 const ck=(v,m)=>{if(!v)throw Error(m)},max=(a,b)=>a>b?a:b;
 let seed=38013;const rnd=m=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return(seed>>>8)%m};
 const slot=(j,p)=>BigInt(j&1?1:-1)*p[j>>1];
 function unsafe(h,q,F){let t=0n;for(let j=0;j<h.length;j++)if(h[j]!==null&&F.includes(j>>1))t=max(t,q.denominator*h[j]-slot(j,q.numerators));return h.some((a,j)=>a!==null&&!F.includes(j>>1)&&q.denominator*a-slot(j,q.numerators)>t)}
 let counts={frontiers:0,checks:0,certified:0,counterexample:0,unknown:0,unknown_safe:0,unknown_unsafe:0,stale:0,prefix_rejects:0,scaled_prefix_accepts:0,pointwise_nodes:0,fallback_nodes:0,frontier_nodes:0,comparisons:0,suffix_checks:0};
 for(const [N,R] of [[2,1n],[2,2n],[3,1n]]){
  let H=S.hs(N,R);
  for(let t=0;t<24;t++){
   let old=[],M=H;
   for(let k=0;k<t%4;k++){
    let q={numerators:Array.from({length:N},()=>BigInt(rnd(11)-5)),denominator:BigInt(1+rnd(4)),label:Array.from({length:N},()=>rnd(2)?1:-1)};old.push(q);M=M.filter(h=>S.compatible(h,q,q.label))
   }
   let f=G.anchorFrontier(N,R,old);ck(f.status==="complete","frontier cap");counts.frontiers++;counts.frontier_nodes+=f.stats.nodes;
   let tr=old.map(q=>({...q,numerators:q.numerators.map(x=>3n*x),denominator:3n*q.denominator}));
   let q0={numerators:Array(N).fill(0n),denominator:1n};
   ck(G.frontierTransport(f,tr,q0,[]).status===G.frontierPoint(f,q0,[]).status,"scaled prefix");counts.scaled_prefix_accepts++;
   if(tr.length){let wrong=tr.map(q=>({...q,label:q.label.slice()}));wrong[0].label[0]*=-1;let rejected=false;try{G.frontierTransport(f,wrong,q0,[])}catch(e){rejected=String(e).includes("prefix mismatch")}ck(rejected,"prefix mismatch accepted");counts.prefix_rejects++}
   for(let k=0;k<3;k++){
    let q={numerators:Array.from({length:N},()=>BigInt(rnd(11)-5)),denominator:BigInt(1+rnd(4)),label:Array.from({length:N},()=>rnd(2)?1:-1)};
    tr.push(q);M=M.filter(h=>S.compatible(h,q,q.label));
    for(let j=0;j<8;j++){
     let p={numerators:Array.from({length:N},()=>BigInt(rnd(13)-6)),denominator:BigInt(1+rnd(4))},F=Array.from({length:N},(_,i)=>i).filter(()=>rnd(2)),expected=M.some(h=>unsafe(h,p,F));
     const z=G.frontierTransport(f,tr,p,F),p0=G.dominance(N,R,tr,p,F);
     ck(p0.status===(expected?"counterexample":"certified"),"point baseline");
     counts.checks++;counts.pointwise_nodes+=p0.stats.nodes;counts.comparisons+=z.checks;counts.suffix_checks+=z.suffix_checks;counts.stale+=z.stale;
     if(z.status==="certified"){ck(!expected,"unsafe transport");counts.certified++}
     else if(z.status==="counterexample"){ck(expected&&tr.every(q=>S.compatible(z.witness,q,q.label))&&unsafe(z.witness,p,F),"stale counterexample returned");counts.counterexample++}
     else{ck(z.status==="unknown","unknown status");counts.unknown++;counts[expected?"unknown_unsafe":"unknown_safe"]++;counts.fallback_nodes+=p0.stats.nodes}
    }
   }
  }
 }
 return {scope:"fixed-prefix frontier; append-only public history; exact pointwise fallback for stale witnesses",counts}
};
const densePolyhedral=function densePolyhedral(G,S){
 const ck=(v,m)=>{if(!v)throw Error(m)},abs=x=>x<0n?-x:x;
 let rows=[];
 for(const R of [16n,1024n,10n**30n]){
  const N=3,F=[0,1],C=[R/2n,R/3n],tr=[];
  for(let i of F){let X=2n*R+C[i]+1n;for(let a of [-1n,1n])for(let b of [-1n,1n]){
   let p=Array(N).fill(0n),z=Array(N).fill(1);p[i]=a*X;p[2]=b*2n*R;z[i]=Number(-a);z[2]=Number(b);tr.push({numerators:p,denominator:1n,label:z})
  }}
  const f=G.anchorFrontier(N,R,tr),s=G.anchorFrontier(N,R,tr,{focus:F});ck(f.status==="complete"&&s.status==="complete","dense frontier");
  let work={points:0,pointwise_nodes:0,pointwise_relaxations:0,universal_comparisons:0,specific_comparisons:0,safe:0,unsafe:0};
  for(let k=0n;k<64n;k++){
   let p=(k%8n-4n)*R/8n,x=(k/8n-4n)*R/4n,y=(k*5n%17n-8n)*R/8n;
   let q={numerators:[x,y,p],denominator:1n},expected=abs(x)<C[0]+abs(p)&&abs(y)<C[1]+abs(p),z=G.frontierPoint(f,q,F),a=G.frontierPoint(s,q,F),b=G.dominance(N,R,tr,q,F);
   ck([z,a,b].every(v=>v.status===(expected?"counterexample":"certified")),"dense transport parity");work.points++;work[expected?"unsafe":"safe"]++;work.pointwise_nodes+=b.stats.nodes;work.pointwise_relaxations+=b.stats.relaxations;work.universal_comparisons+=z.checks;work.specific_comparisons+=a.checks
  }
  rows.push({R,universal:{nodes:f.stats.nodes,records:f.records.length,relaxations:f.stats.relaxations,anchor_relaxations:f.stats.anchor_relaxations},specific:{nodes:s.stats.nodes,records:s.records.length,relaxations:s.stats.relaxations,anchor_relaxations:s.stats.anchor_relaxations},work})
 }
 return G.serialize({scope:"64 analytic price decisions per range, both focus and nuisance prices change; one fixed public transcript per range",rows})
};
const G=fastEnvelope380(),S=sliceBisection380(),mode=process.argv[2]??'all';
if(!['all','audit','regions','transport','dense','repair'].includes(mode))throw Error('unknown mode');
const r={};if(mode==='all'||mode==='audit')r.audit=polyhedralAudit(G,S);if(mode==='all'||mode==='regions')r.regions=structuredRegions(G,S);if(mode==='all'||mode==='transport')r.transport=transportAudit(G,S);if(mode==='all'||mode==='dense')r.dense=densePolyhedral(G,S);if(mode==='all'||mode==='repair')r.repair=repairAudit(G,S);console.log(JSON.stringify(r,null,2));
