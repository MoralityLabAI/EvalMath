// EXTREMAL-22 sparse indexed execution audit, Node >=18.
import {fastEnvelope380} from './envelope_graph.mjs';
import {sliceBisection380} from './slice_bisection.mjs';
import {frontierControl380} from './frontier_control.mjs';
import {witnessCodec380} from './frontier_codec.mjs';
import {packedFrontier380} from './frontier_packed.mjs';
import {packedRepair380} from './frontier_packed_repair.mjs';
import {compactControl380} from './frontier_compact_control.mjs';
const indexedCampaign380=function indexedCampaign380(G,S,C,K,P,RF,F){
 const ck=(v,m)=>{if(!v)throw Error(m)},M=F(G,S,C,K,P,RF(G,K,P)),same=K.same,init=()=>({payload:null,lastFallback:0});
 const equalBytes=(a,b)=>a===null&&b===null||a!==null&&b!==null&&a.length===b.length&&a.every((v,i)=>v===b[i]);
 let roots=Array.from({length:16},(_,i)=>M.makeRoot(38023100+i)),seed=38022;
 const rnd=m=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return(seed>>>8)%m};
 const configs=[
  {id:"expanded",opt:{}},
  {id:"streaming",opt:{packed:true}},
  {id:"indexed",opt:{packed:true,indexed:true}},
  {id:"memo",opt:{packed:true,indexed:true,memoSuffix:true}},
  {id:"memo_bigint",opt:{packed:true,indexed:true,memoSuffix:true,numberPath:false}},
  {id:"memo_repair",opt:{packed:true,indexed:true,memoSuffix:true,packedRepair:true}}
 ];
 let lookupAudit={receipts:0,point:0,transport:0,status_only:0,parity_checks:0,forced_bigint_checks:0,memo_hits:0,memo_misses:0,logical_suffix_checks:0,actual_suffix_checks:0,nomemo_actual_suffix_checks:0,streaming_reads:0,indexed_reads:0,typed_bytes:0,peak_typed_bytes:0,explicit:0,prefix_rejects:0,scaled_prefix:0,view_isolation:0,unknown:0,wide:[],malformed:0};
 function test(f,history,queries,{explicit=null,doPrefix=false}={}){
  let payload=K.encode(f).payload,stream=P.open(payload,history),plain=P.open(payload,history,{indexed:true}),memo=P.open(payload,history,{indexed:true,memoSuffix:true}),big=P.open(payload,history,{indexed:true,memoSuffix:true,numberPath:false});
  let point=P.open(payload,null,{indexed:true,memoSuffix:true});
  lookupAudit.receipts++;
  for(let {q,F} of queries){
   let ref=G.frontierTransport(f,history,q,F),r=stream.lookup(q,F);
   ck(same(ref,r),"streaming reference");
   for(let v of [plain,memo,big]){
    let actual=v.lookup(q,F);ck(same(actual,ref),"index reference");lookupAudit.parity_checks++;
    let {witness,...expected}=ref;ck(same(v.lookup(q,F,{witness:false}),expected),"status only");lookupAudit.status_only++;
   }
   ck(same(point.lookup(q,F),G.frontierPoint(f,q,F)),"point parity");lookupAudit.point++;
   lookupAudit.transport++;lookupAudit.forced_bigint_checks++;
   lookupAudit.logical_suffix_checks+=2*ref.suffix_checks;
   if(ref.status==="unknown")lookupAudit.unknown++;
   if(explicit&&ref.status!=="unknown"){
    let z=explicit(q,F);ck((ref.status==="counterexample")===z,"explicit reference");lookupAudit.explicit++
   }
  }
  ck(memo.stats.actual_suffix_checks<=plain.stats.actual_suffix_checks,"memo scan monotone");
  lookupAudit.memo_hits+=memo.stats.suffix_memo_hits;lookupAudit.memo_misses+=memo.stats.suffix_memo_misses;
  lookupAudit.actual_suffix_checks+=memo.stats.actual_suffix_checks;lookupAudit.nomemo_actual_suffix_checks+=plain.stats.actual_suffix_checks;
  lookupAudit.streaming_reads+=stream.stats.lookup_ints;lookupAudit.indexed_reads+=memo.stats.index_slot_reads;
  lookupAudit.typed_bytes+=memo.stats.index_bytes;lookupAudit.peak_typed_bytes=Math.max(lookupAudit.peak_typed_bytes,memo.stats.index_bytes);
  ck(memo.stats.lookup_ints===0&&memo.stats.lookup_bytes===0,"indexed reread encoded varint");
  if(doPrefix){
   let scaled=history.map((q,i)=>i<f.history.length?{...q,numerators:q.numerators.map(x=>3n*x),denominator:q.denominator*3n}:q);
   let v=P.open(payload,scaled,{indexed:true,memoSuffix:true});
   for(let {q,F} of queries.slice(0,2))ck(same(v.lookup(q,F),G.frontierTransport(f,history,q,F)),"scaled prefix parity");
   lookupAudit.scaled_prefix++;
   let wrong=history.map(q=>({...q,label:q.label.slice()}));wrong[0].label[0]*=-1;
   let reject=false;try{P.open(payload,wrong,{indexed:true,memoSuffix:true})}catch(e){reject=String(e).includes("prefix label mismatch")}
   ck(reject,"prefix mismatch");lookupAudit.prefix_rejects++;
   // The view owns prepared suffix labels, prices and denominator; later
   // external mutation must not affect its bound immutable history.
   let external=history.map(q=>({...q,numerators:q.numerators.slice(),label:q.label.slice()})),v0=P.open(payload,external,{indexed:true,memoSuffix:true});
   if(external.length>f.history.length){external.at(-1).label[0]*=-1;external.at(-1).numerators[0]+=123n}
   for(let {q,F} of queries.slice(0,2))ck(same(v0.lookup(q,F),G.frontierTransport(f,history,q,F)),"view snapshot");
   lookupAudit.view_isolation++;
  }
 }
 for(let root of roots){
  let H=S.hs(root.N,root.R),history=root.epochs.at(-1).history,rem=H.filter(h=>history.every(t=>S.compatible(h,t,t.label)));
  function explicit(q,F){
   return rem.some(h=>{let top=0n,d=h.map((a,k)=>a===null?null:q.denominator*a-BigInt(k&1?1:-1)*q.numerators[k>>1]);for(let k=0;k<d.length;k++)if(d[k]!==null&&F.includes(k>>1)&&d[k]>top)top=d[k];return d.some((x,k)=>x!==null&&!F.includes(k>>1)&&x>top)})
  }
  for(let e of root.epochs)for(let scope of [null,[],[0]]){
   let f=G.anchorFrontier(root.N,root.R,e.history,{focus:scope,nodeCap:3000});
   let qs=Array.from({length:12},()=>({q:{numerators:Array.from({length:root.N},()=>BigInt(rnd(17)-8)),denominator:BigInt(1+rnd(5))},F:scope??Array.from({length:root.N},(_,i)=>i).filter(()=>rnd(2))}));
   test(f,history,qs.concat(qs),{explicit,doPrefix:true});
  }
 }
 for(let [N,R] of [[9,0n],[65,1n],[3,2n**51n],[3,2n**52n],[3,10n**100n]]){
  let f={status:"complete",N,R,focus:null,history:[],records:Array.from({length:2*N},(_,slot)=>({slot,demand:R,relative:Array.from({length:2*N},(_,j)=>j).filter(j=>(j>>1)!==(slot>>1)).map(j=>[j,null]),witness:Array.from({length:2*N},(_,j)=>j===slot?R:null)}))};
  let qs=[];for(let D of [1n,2n,3n,10n**30n])for(let F of [[],[N-1],Array.from({length:N},(_,i)=>i)])qs.push({q:{numerators:Array.from({length:N},(_,i)=>i%2?-R:R),denominator:D},F});
  for(let x of [2n**53n-1n,2n**53n])qs.push({q:{numerators:Array(N).fill(x),denominator:1n},F:[]});
  test(f,[],qs);let p=K.encode(f).payload,v=P.open(p,[],{indexed:true,memoSuffix:true});for(let {q,F} of qs)v.lookup(q,F,{witness:false});
  lookupAudit.wide.push({N,R:String(R),bytes:p.length,typed_bytes:v.stats.index_bytes,bigint_values:v.stats.index_bigint_values,number_calls:v.stats.number_calls,bigint_calls:v.stats.bigint_calls})
 }
 let inc=G.anchorFrontier(3,1n,[{price2:[0n,0n,0n],label:[1,1,1]}],{nodeCap:1});ck(inc.status==="unknown","incomplete fixture");
 test(inc,inc.history,[{q:{price2:[0n,0n,0n]},F:[0]}]);
 let bad=K.encode(inc).payload;
 for(let i=0;i<bad.length;i++){let reject=false;try{P.open(bad.slice(0,i),null,{indexed:true,memoSuffix:true})}catch(e){reject=String(e).startsWith("Error: packed:")}ck(reject,"truncation accepted");lookupAudit.malformed++}
 const fields=["work","nodes","relaxations","propagation_checks","anchor_relaxations","comparison_checks","suffix_checks","prefix_checks","lookup_checks","serialization_units","cache_bytes","peak_candidate_bytes","builds","repairs","build_failures","over_cap","incomplete","evictions","cache_uses","unknowns","fallbacks","point_calls","correct","requests","encoded_bytes","copied_bytes","history_hits","record_hits","avoided_encode_bytes"];
 const extra=["decoded_records","packed_open_ints","packed_prefix_checks","packed_lookup_calls","packed_lookup_ints","packed_materializations","packed_indexed_slots","packed_index_bytes","packed_index_bigint_values","packed_index_slot_reads","packed_suffix_memo_hits","packed_suffix_memo_misses","packed_actual_suffix_checks","repair_materializations","repair_expansions"];
 const rows=[],audit={roots:roots.length,trajectories:0,epochs:0,exact_classifications:0,field_checks:0,payload_checks:0,live_epochs:0};
 for(let cap of [32,64,128,1024])for(let arm of ["transport","scoped","universal"]){
  let sums=Object.fromEntries(configs.map(c=>[c.id,{peak_typed_index_bytes:0}]));
  for(let root of roots){
   let states=configs.map(init);audit.trajectories++;
   for(let epoch of root.epochs){
    let a=arm==="transport"?states[0].payload===null?"U":"T":arm==="scoped"?"S":"U",live=root.seed%4===0;
    const os=configs.map((c,i)=>M.execute(root,epoch,states[i],a,"binary",cap,{...c.opt,live})),x=os[0];
    for(let q of os.slice(1)){
     for(let k of fields){ck(q.work[k]===x.work[k],"work parity "+k);audit.field_checks++}
     ck(equalBytes(x.next.payload,q.next.payload)&&x.next.lastFallback===q.next.lastFallback,"state parity");audit.payload_checks++;
    }
    for(let [i,q] of os.entries()){
     ck(q.work.correct===q.work.requests&&q.work.cache_bytes<=cap,"exact cap");
     ck(q.work.packed_materializations===0,"status-only witness materialization");
     let s=sums[configs[i].id];s.peak_typed_index_bytes=Math.max(s.peak_typed_index_bytes,q.work.packed_index_bytes);
     for(let k of fields.concat(extra)){
      if(k==="cache_bytes"||k==="peak_candidate_bytes")s[k]=Math.max(s[k]??0,q.work[k]??0);
      else s[k]=(s[k]??0)+(q.work[k]??0)
     }
    }
    ck(os[3].work.packed_actual_suffix_checks<=os[2].work.packed_actual_suffix_checks,"policy memo scans");
    audit.epochs++;audit.exact_classifications+=configs.length*x.work.correct;if(live)audit.live_epochs++;states=os.map(o=>o.next)
   }
  }rows.push({cap,arm,...sums})
 }
 return {scope:"fresh public exact indexed/memoized execution and selective repair parity; logical work unchanged, transient typed bytes and actual counters separate",lookupAudit,audit,rows}
};
console.log(JSON.stringify(indexedCampaign380(fastEnvelope380(),sliceBisection380(),frontierControl380,witnessCodec380(),packedFrontier380(),packedRepair380,compactControl380),null,2));
