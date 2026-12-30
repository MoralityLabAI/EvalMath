// Exact packed repair audit.
import {fastEnvelope380} from './envelope_graph.mjs';
import {sliceBisection380} from './slice_bisection.mjs';
import {frontierControl380} from './frontier_control.mjs';
import {witnessCodec380} from './frontier_codec.mjs';
import {packedFrontier380} from './frontier_packed.mjs';
import {packedRepair380} from './frontier_packed_repair.mjs';
const repairAudit380=function repairAudit380(G,S,C,K,P,R){
 const ck=(v,m)=>{if(!v)throw Error(m)},base=C(G,S),same=(a,b)=>a===null&&b===null||a!==null&&b!==null&&a.length===b.length&&a.every((x,i)=>x===b[i]),sameScope=(a,b)=>a===null?b===null:b!==null&&a.length===b.length&&a.every((x,i)=>x===b[i]);
 let counts={repairs:0,complete:0,unknown:0,over_cap:0,payload_checks:0,work_field_checks:0,clean_anchors:0,dirty_anchors:0,clean_records:0,stale_records:0,dirty_materializations:0,old_records:0,raw_record_hits:0,raw_history_hits:0,copied_bytes:0,seed_checks:0,lookup_checks:0,duplicate_zero_graph:0,scaled_history:0,cold_scope:0,prior_rejections:0};
 const fields=["nodes","relaxations","propagation_checks","anchor_relaxations","comparison_checks","suffix_checks","peak_records","removed"];
 function compare(N,Rng,history,focus,payload,opt={},qs=[]){
  let old=K.decode(payload),prior=sameScope(focus,old.frontier.focus)?old.frontier:null;
  let f=G.anchorFrontier(N,Rng,history,{focus,prior,nodeCap:opt.nodeCap??3000,recordCap:opt.recordCap??10000});
  let e=K.encode(f,{prior:old,cap:f.status==="complete"?opt.cap??Infinity:0});
  let a=R.repair(N,Rng,history,focus,payload,opt);
  ck(a.status===f.status&&a.reason===f.reason&&a.length===e.length&&a.admitted===(e.payload!==null)&&same(a.payload,e.payload),"packed repair status or bytes");
  counts.repairs++;counts.payload_checks++;
  counts[a.status==="unknown"?"unknown":a.admitted?"complete":"over_cap"]++;
  for(let k of fields){ck(a.stats[k]===f.stats[k],"work mismatch "+k);counts.work_field_checks++}
  for(let [to,from] of [["clean_anchors","repair_clean_anchors"],["dirty_anchors","repair_dirty_anchors"],["clean_records","repair_clean_records"],["stale_records","repair_stale_records"],["dirty_materializations","repair_materializations"],["seed_checks","repair_seed_validation_checks"],["cold_scope","repair_cold_scope"]])counts[to]+=a.extra[from];
  counts.old_records+=old.frontier.records.length;counts.raw_record_hits+=a.codec.record_hits;counts.raw_history_hits+=a.codec.history_hits;counts.copied_bytes+=a.codec.copied_bytes;
  if(a.admitted){let v=P.open(a.payload,history);for(let q of qs){let F=focus??q.F;ck(K.same(v.lookup(q.q,F),G.frontierTransport(f,history,q.q,F)),"repaired lookup parity");counts.lookup_checks++}}
  return a
 }
 for(let i=0;i<16;i++){
  let root=base.makeRoot(38022100+i);
  for(let focus of [null,[],[0]]){
   for(let t=0;t<root.epochs.length-1;t++){
    let old=G.anchorFrontier(root.N,root.R,root.epochs[t].history,{focus}),p=K.encode(old).payload,h=root.epochs[t+1].history,q=root.epochs[t+1].batch.slice(0,4);
    for(let opt of [{},{nodeCap:1},{recordCap:1},{cap:16},{numberPath:false}])compare(root.N,root.R,h,focus,p,opt,q);
    let dup=old.history.concat(old.history.at(-1)),a=compare(root.N,root.R,dup,focus,p,{},q);ck(a.stats.nodes===0&&a.extra.repair_materializations===0,"duplicate rebuild");counts.duplicate_zero_graph++;
    let scaled=h.map((v,j)=>j<old.history.length?{...v,numerators:v.numerators.map(x=>x*3n),denominator:v.denominator*3n}:v);
    let b=compare(root.N,root.R,scaled,focus,p,{},q);ck(b.codec.history_hits===0,"copied differently encoded rational prefix");counts.scaled_history++;
    compare(root.N,root.R,h,focus===null?[0]:null,p,{},q);
   }
  }
 }
 // Huge BigInt / wide-mask exact singleton frontier with a duplicate
 // zero observation whose all-positive labels match positive slots only.
 for(let [N,Rng] of [[9,0n],[65,1n],[3,10n**100n]]){
  let old={status:"complete",N,R:Rng,focus:null,history:[],records:Array.from({length:2*N},(_,slot)=>({slot,demand:Rng,relative:Array.from({length:2*N},(_,i)=>i).filter(i=>(i>>1)!==(slot>>1)).map(i=>[i,null]),witness:Array.from({length:2*N},(_,i)=>i===slot?Rng:null)}))};
  let p=K.encode(old).payload;compare(N,Rng,[],null,p,{},[{q:{numerators:Array(N).fill(0n),denominator:1n},F:[]}])
 }
 // Incomplete prior and nonextending history must fail closed.
 let incomplete=G.anchorFrontier(3,1n,[{price2:[0n,0n,0n],label:[1,1,1]}],{nodeCap:1});
 ck(incomplete.status==="unknown","incomplete fixture");let p=K.encode(incomplete).payload;
 for(let [payload,h] of [[p,incomplete.history],[K.encode(G.anchorFrontier(2,1n,[{price2:[0n,0n],label:[1,1]}])).payload,[{price2:[0n,0n],label:[-1,1]}]]]){
  let ok=false;try{let d=K.decode(payload).frontier;R.repair(d.N,d.R,h,d.focus,payload)}catch(e){ok=String(e).includes("prior domain/completeness")||String(e).includes("prefix label mismatch")}ck(ok,"invalid prior accepted");counts.prior_rejections++
 }
 return {scope:"exact same-scope packed repair and cold scope transitions, including caps, literal history encoding and wide witnesses",counts}
};
const G=fastEnvelope380(),K=witnessCodec380(),P=packedFrontier380();console.log(JSON.stringify(repairAudit380(G,sliceBisection380(),frontierControl380,K,P,packedRepair380(G,K,P)),null,2));
