// Exact interval proof and cache campaign. Node >=18; modes audit/small/wide/all.
import {fastEnvelope380} from './envelope_graph.mjs';
import {sliceBisection380} from './slice_bisection.mjs';
import {reuse380} from './slice_reuse.mjs';
import {intervalAudit} from './interval_audit.mjs';
import {denseReuse} from './interval_amortization.mjs';
const intervalCampaign=function intervalCampaign(GF,SF,UF,A,Dense,mode="all"){
 const G=GF(),S=SF(),U=UF(G,S),ck=(v,m)=>{if(!v)throw Error(m)};
 const out={scope:"public exact interval dominance and proof-carrying cache; no model or statistical generalization claim"};
 function unsafe(h,q,f,k){
  const D=q.denominator,p=q.numerators;
  const d=h.map((a,j)=>a===null?null:D*a-BigInt(j&1?1:-1)*((j>>1)===f?k:p[j>>1]));
  let t=0n;for(let j of [2*f,2*f+1])if(d[j]!==null&&d[j]>t)t=d[j];
  return d.some((v,j)=>(j>>1)!==f&&v!==null&&v>t)
 }
 function verifyProofs(N,R,r,H){
  let points=0,uses=0,proofs=0,distinct=0;
  for(let p of r.proofs){
   ck(p.id===proofs&&p.prefix<=r.trace.length,"proof prefix/id");proofs++;
   let M=H.filter(h=>r.trace.slice(0,p.prefix).every(q=>S.compatible(h,q,q.label)));
   // Verify the actual cap, whether or not it is an exact envelope.
   ck(M.every(h=>G.le(h,p.receipt.upper)),"recorded upper cap unsound");
   for(let [l,u] of p.safe)for(let k=l;k<=u;k++){
    ck(!M.some(h=>unsafe(h,p.query,p.focus,k)),"unsafe cached interval");points++;
   }
   if(p.kind==="interval_search"){
    distinct++;
    // Complete partition also independently checks every omitted point.
    for(let [l,u] of p.receipt.unsafe)for(let k=l;k<=u;k++){
     ck(M.some(h=>unsafe(h,p.query,p.focus,k)),"false unsafe interval");points++;
    }
   }
  }
  for(let u of r.cacheUses){
   let p=r.proofs[u.proof],q=r.trace[u.prefix];
   ck(p&&p.prefix<=u.prefix&&q,"cache receipt prefix");
   ck(p.safe.some(([l,h])=>l<=u.k&&u.k<=h),"cache use outside interval");
   ck(q.numerators.every((v,i)=>2n*v===q.denominator*(i===p.focus?u.k:p.query.numerators[i])),"cache use changed nuisance prices");
   uses++;
  }
  return {points,uses,proofs,interval_proofs:distinct};
 }
 if(mode==="audit"||mode==="all"){
  out.audit=A(G,S);
  // All four observations are public. An actual compatible hypothesis
  // has both focus demands zero and positive nuisance demand one.
  const tr=[];for(let x of [-4n,4n])for(let y of [-2n,2n])tr.push({numerators:[x,y],denominator:1n,label:[x<0n?1:-1,y<0n?-1:1]});
  const q={numerators:[0n,0n],denominator:2n},r=G.sliceIntervals(2,1n,tr,q,0,-4n,4n);
  const M=S.hs(2,1n).filter(h=>tr.every(t=>S.compatible(h,t,t.label)));
  ck(r.status==="complete"&&r.safe.length===2&&r.safe[0][1]===-2n&&r.safe[1][0]===2n,"interior hole fixture");
  for(let k=-4n;k<=4n;k++)ck(r.unsafe.some(([l,u])=>l<=k&&k<=u)===M.some(h=>unsafe(h,q,0,k)),"hole parity");
  out.hole={trace:tr,query:q,focus:0,lo:-4n,hi:4n,survivors:M.length,...r};
 }
 if(mode==="small"||mode==="all"){
  let rows=[];
  const configs=[[2,1n],[2,2n],[3,1n]],adversaries=["max_survivors","positive_preference","seeded_legal"];
  for(let [N,R] of configs)for(let adv of adversaries){
   let H=S.hs(N,R),point=U.replay(N,R,adv,{name:"point",returnTrace:true}),cached=U.replay(N,R,adv,{name:"interval",intervalCache:true,returnTrace:true});
   let lazy=U.replay(N,R,adv,{name:"lazy",intervalCache:"lazy",returnTrace:true});
   const verified=verifyProofs(N,R,cached,H),lazyVerified=verifyProofs(N,R,lazy,H);
   for(const z of [cached,lazy])ck(point.stats.queries===z.stats.queries&&JSON.stringify(G.serialize(point.trace))===JSON.stringify(G.serialize(z.trace)),"point/interval trace parity");
   rows.push({N,R,adv,queries:point.stats.queries,point:point.stats,interval:cached.stats,lazy:lazy.stats,verified,lazyVerified});
  }
  const empty=()=>({graph_nodes:0,dominance_calls:0,interval_calls:0,anchor_relaxations:0,cache_hits:0,relaxations:0,cap_row_checks:0,unknown:0,promotions:0});
  const verification=()=>({points:0,uses:0,proofs:0,interval_proofs:0});
  const summary=rows.reduce((s,r)=>{s.runs++;s.queries+=r.queries;
   for(let name of ["point","interval","lazy"]){let stats=r[name];
    s[name].graph_nodes+=stats.dominance_nodes+stats.envelope_nodes+stats.interval_nodes;
    s[name].dominance_calls+=stats.dominance_calls;s[name].interval_calls+=stats.interval_calls;s[name].anchor_relaxations+=stats.interval_anchor_relaxations;
    s[name].cache_hits+=stats.interval_cache_hits;s[name].relaxations+=stats.graph_relaxations;s[name].cap_row_checks+=stats.cap_row_checks;s[name].unknown+=stats.dominance_unknown+stats.interval_unknown;s[name].promotions+=stats.interval_promotions;
   }
   for(let k of Object.keys(r.verified)){s.verified[k]+=r.verified[k];s.lazyVerified[k]+=r.lazyVerified[k]}return s
  },{runs:0,queries:0,point:empty(),interval:empty(),lazy:empty(),verified:verification(),lazyVerified:verification()});
  out.small={summary,rows};
 }
 if(mode==="wide"||mode==="all"){
  let rows=[];
  for(let R of [1024n,10n**30n])for(let intervalCache of [false,true,"lazy"]){
   const r=U.solve(2,R,()=>[1,1],{intervalCache,nodeCap:1000});
   const h=[null,R,null,R],a=G.capSweeps(2,R,r.trace,null,{passes:4});
   ck(r.price.every(v=>v===R)&&r.trace.every(q=>S.compatible(h,q,q.label))&&a.a.every((v,j)=>v===null||v<=BigInt(j&1?1:-1)*r.price[j>>1]),"wide certificate");
   // Independently verify all upper-cap proof records from their
   // public prefixes. No enumeration over the huge price range.
   let capProofs=0;
   for(let p of r.proofs)if(p.kind==="upper_cap"){
     const b=G.capSweeps(2,R,r.trace.slice(0,p.prefix),null,{passes:4});
     ck(G.le(b.a,p.receipt.upper),"wide fresh cap doesn't prove recorded cap");
     ck(b.a.every((v,j)=>(j>>1)===p.focus||v===null||2n*v<=BigInt(j&1?1:-1)*p.query.numerators[j>>1]),"wide upper-cap certificate");capProofs++;
   }else{
     let k=G.sliceIntervals(2,R,r.trace.slice(0,p.prefix),p.query,p.focus,-2n*R,2n*R,{nodeCap:1000});
     ck(k.status==="complete"&&p.safe.every(([l,u])=>k.safe.some(([a,b])=>a<=l&&u<=b)),"wide interval replay");
   }
   rows.push({R,intervalCache,stats:r.stats,proofs:r.proofs.length,capProofs,independent_exact:a.exact});
  }
  out.wide=rows;
 }
 if(mode==="dense"||mode==="all")out.dense=Dense(G,S);
 return G.serialize(out)
};
const mode=process.argv[2]??'all'; if(!['all','audit','small','wide','dense'].includes(mode))throw Error('unknown mode');
console.log(JSON.stringify(intervalCampaign(fastEnvelope380,sliceBisection380,reuse380,intervalAudit,denseReuse,mode),null,2));
