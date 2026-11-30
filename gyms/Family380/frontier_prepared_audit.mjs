// EXTREMAL-23 prepared expanded exact audit, Node >=18.
import {fastEnvelope380} from './envelope_graph.mjs';
import {sliceBisection380} from './slice_bisection.mjs';
import {frontierControl380} from './frontier_control.mjs';
import {witnessCodec380} from './frontier_codec.mjs';
import {packedFrontier380} from './frontier_packed.mjs';
import {preparedFrontier380} from './frontier_prepared.mjs';
import {compactControl380} from './frontier_compact_control.mjs';
const preparedAudit380=function preparedAudit380(G,S,C,K,P,E,F){
 const ck=(v,m)=>{if(!v)throw Error(m)},M=F(G,S,C,K,P,null,E),same=K.same,init=()=>({payload:null,lastFallback:0});
 const equalBytes=(a,b)=>a===null&&b===null||a!==null&&b!==null&&a.length===b.length&&a.every((v,i)=>v===b[i]);
 let roots=Array.from({length:16},(_,i)=>M.makeRoot(38024100+i)),seed=38023;
 const rnd=m=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return(seed>>>8)%m};
 let audit={receipts:0,point:0,transport:0,prepared_checks:0,status_only:0,sparse_checks:0,explicit:0,unknown:0,stale:0,prefix_rejects:0,scaled_prefix:0,view_isolation:0,actual_nomemo:0,actual_memo:0,memo_hits:0,memo_misses:0,wide:0};
 function test(f,history,queries,{explicit=null,doPrefix=false}={}){
  const payload=K.encode(f).payload,plain=E.prepare(f,history),memo=E.prepare(f,history,{memoSuffix:true}),sparse=P.open(payload,history,{indexed:true,memoSuffix:true}),point=E.prepare(f,null,{memoSuffix:true});
  audit.receipts++;
  for(let {q,F} of queries){
   const ref=G.frontierTransport(f,history,q,F);audit.transport++;
   if(ref.status==="unknown")audit.unknown++;audit.stale+=ref.stale;
   for(let v of [plain,memo]){
    ck(same(v.lookup(q,F),ref),"prepared full parity");audit.prepared_checks++;
    const {witness,...expected}=ref;ck(same(v.lookup(q,F,{witness:false}),expected),"prepared status parity");audit.status_only++;
   }
   ck(same(sparse.lookup(q,F),ref),"sparse parity");audit.sparse_checks++;
   ck(same(point.lookup(q,F),G.frontierPoint(f,q,F)),"point parity");audit.point++;
   if(explicit&&ref.status!=="unknown"){ck((ref.status==="counterexample")===explicit(q,F),"explicit reference");audit.explicit++}
  }
  ck(memo.stats.actual_suffix_checks<=plain.stats.actual_suffix_checks,"memo scan monotone");
  audit.actual_nomemo+=plain.stats.actual_suffix_checks;audit.actual_memo+=memo.stats.actual_suffix_checks;audit.memo_hits+=memo.stats.suffix_memo_hits;audit.memo_misses+=memo.stats.suffix_memo_misses;
  if(doPrefix){
   let scaled=history.map((q,i)=>i<f.history.length?{...q,numerators:q.numerators.map(x=>3n*x),denominator:3n*q.denominator}:q),v=E.prepare(f,scaled,{memoSuffix:true});
   for(let {q,F} of queries.slice(0,2))ck(same(v.lookup(q,F),G.frontierTransport(f,history,q,F)),"scaled prefix parity");
   audit.scaled_prefix++;
   let wrong=history.map(q=>({...q,label:q.label.slice()}));wrong[0].label[0]*=-1;let rejected=false;
   try{E.prepare(f,wrong)}catch(e){rejected=String(e).includes("prefix label mismatch")}ck(rejected,"changed prefix accepted");audit.prefix_rejects++;
   let external=history.map(q=>({...q,numerators:q.numerators.slice(),label:q.label.slice()})),snap=E.prepare(f,external,{memoSuffix:true});
   if(external.length>f.history.length){external.at(-1).label[0]*=-1;external.at(-1).numerators[0]+=999n}
   for(let {q,F} of queries.slice(0,2))ck(same(snap.lookup(q,F),G.frontierTransport(f,history,q,F)),"snapshot parity");audit.view_isolation++;
  }
 }
 for(let root of roots){
  let H=S.hs(root.N,root.R),history=root.epochs.at(-1).history,rem=H.filter(h=>history.every(t=>S.compatible(h,t,t.label)));
  function explicit(q,F){return rem.some(h=>{let top=0n,d=h.map((a,k)=>a===null?null:q.denominator*a-BigInt(k&1?1:-1)*q.numerators[k>>1]);for(let k=0;k<d.length;k++)if(d[k]!==null&&F.includes(k>>1)&&d[k]>top)top=d[k];return d.some((x,k)=>x!==null&&!F.includes(k>>1)&&x>top)})}
  for(let e of root.epochs)for(let scope of [null,[],[0]]){
   let f=G.anchorFrontier(root.N,root.R,e.history,{focus:scope,nodeCap:3000});
   let qs=Array.from({length:12},()=>({q:{numerators:Array.from({length:root.N},()=>BigInt(rnd(17)-8)),denominator:BigInt(1+rnd(5))},F:scope??Array.from({length:root.N},(_,i)=>i).filter(()=>rnd(2))}));
   test(f,history,qs.concat(qs),{explicit,doPrefix:true})
  }
 }
 for(let [N,R] of [[9,0n],[65,1n],[3,2n**52n],[3,10n**100n]]){
  let f={status:"complete",N,R,focus:null,history:[],records:Array.from({length:2*N},(_,slot)=>({slot,demand:R,relative:Array.from({length:2*N},(_,j)=>j).filter(j=>(j>>1)!==(slot>>1)).map(j=>[j,null]),witness:Array.from({length:2*N},(_,j)=>j===slot?R:null)}))};
  let qs=[];for(let D of [1n,2n,10n**30n])for(let F of [[],[N-1],Array.from({length:N},(_,i)=>i)])qs.push({q:{numerators:Array.from({length:N},(_,i)=>i%2?-R:R),denominator:D},F});
  test(f,[],qs);audit.wide++;
 }
 let inc=G.anchorFrontier(3,1n,[{price2:[0n,0n,0n],label:[1,1,1]}],{nodeCap:1});ck(inc.status==="unknown","unknown fixture");
 test(inc,inc.history,[{q:{price2:[0n,0n,0n]},F:[0]}]);
 let configs=[{id:"reference",opt:{}},{id:"prepared",opt:{prepared:true}},{id:"prepared_memo",opt:{prepared:true,preparedMemo:true}},{id:"sparse_memo",opt:{packed:true,indexed:true,memoSuffix:true}}];
 const fields=["work","nodes","relaxations","propagation_checks","anchor_relaxations","comparison_checks","suffix_checks","prefix_checks","lookup_checks","serialization_units","cache_bytes","peak_candidate_bytes","builds","repairs","build_failures","over_cap","incomplete","evictions","cache_uses","unknowns","fallbacks","point_calls","correct","requests","encoded_bytes","copied_bytes","history_hits","record_hits","avoided_encode_bytes"];
 const extra=["decoded_records","prepared_prefix_checks","prepared_prepared_suffix_rows","prepared_lookup_calls","prepared_actual_suffix_checks","prepared_suffix_memo_hits","prepared_suffix_memo_misses","prepared_witness_returns","packed_prefix_checks","packed_actual_suffix_checks","packed_suffix_memo_hits","packed_index_bytes","packed_materializations"];
 const rows=[],policy={roots:roots.length,trajectories:0,epochs:0,exact_classifications:0,field_checks:0,payload_checks:0,live_epochs:0};
 for(let cap of [32,64,128,1024])for(let arm of ["transport","scoped","universal"]){
  let sums=Object.fromEntries(configs.map(c=>[c.id,{}]));
  for(let root of roots){
   let states=configs.map(init);policy.trajectories++;
   for(let e of root.epochs){
    let action=arm==="transport"?states[0].payload===null?"U":"T":arm==="scoped"?"S":"U",live=root.seed%4===0;
    const os=configs.map((c,i)=>M.execute(root,e,states[i],action,"binary",cap,{...c.opt,live})),x=os[0];
    for(let q of os.slice(1)){
     for(let k of fields){ck(q.work[k]===x.work[k],"matched work "+k);policy.field_checks++}
     ck(equalBytes(q.next.payload,x.next.payload)&&q.next.lastFallback===x.next.lastFallback,"next state");policy.payload_checks++;
    }
    ck(os[2].work.prepared_actual_suffix_checks<=os[1].work.prepared_actual_suffix_checks,"policy suffix memo");
    for(let [i,q] of os.entries()){
     ck(q.work.correct===q.work.requests&&q.work.cache_bytes<=cap&&q.work.prepared_witness_returns===0&&q.work.packed_materializations===0,"exact policy");
     let s=sums[configs[i].id];
     for(let k of fields.concat(extra)){
      if(["cache_bytes","peak_candidate_bytes","packed_index_bytes"].includes(k))s[k]=Math.max(s[k]??0,q.work[k]??0);
      else s[k]=(s[k]??0)+(q.work[k]??0)
     }
    }
    policy.epochs++;policy.exact_classifications+=os.length*x.work.correct;if(live)policy.live_epochs++;states=os.map(o=>o.next);
   }
  }rows.push({cap,arm,...sums})
 }
 return {scope:"fresh public prepared expanded matched memo and representation controls; exact logical parity; native timing separate",audit,policy,rows}
};
console.log(JSON.stringify(preparedAudit380(fastEnvelope380(),sliceBisection380(),frontierControl380,witnessCodec380(),packedFrontier380(),preparedFrontier380(),compactControl380),null,2));
