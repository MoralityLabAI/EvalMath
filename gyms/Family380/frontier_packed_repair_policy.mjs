// Exact full-policy packed repair audit, Node >=18.
import {fastEnvelope380} from './envelope_graph.mjs';
import {sliceBisection380} from './slice_bisection.mjs';
import {frontierControl380} from './frontier_control.mjs';
import {witnessCodec380} from './frontier_codec.mjs';
import {packedFrontier380} from './frontier_packed.mjs';
import {packedRepair380} from './frontier_packed_repair.mjs';
import {compactControl380} from './frontier_compact_control.mjs';
const repairPolicy380=function repairPolicy380(G,S,C,K,P,RF,F){
 const ck=(v,m)=>{if(!v)throw Error(m)},M=F(G,S,C,K,P,RF(G,K,P)),same=(a,b)=>a===null&&b===null||a!==null&&b!==null&&a.length===b.length&&a.every((x,i)=>x===b[i]),init=()=>({payload:null,lastFallback:0});
 const fields=["work","nodes","relaxations","propagation_checks","anchor_relaxations","comparison_checks","suffix_checks","prefix_checks","lookup_checks","serialization_units","cache_bytes","peak_candidate_bytes","builds","repairs","build_failures","over_cap","incomplete","evictions","cache_uses","unknowns","fallbacks","point_calls","correct","requests","encoded_bytes","copied_bytes","history_hits","record_hits","avoided_encode_bytes"];
 const extra=["decoded_bytes","decoded_records","decoded_history","read_ints","measured_ints","written_ints","validated_records","packed_open_bytes","packed_open_ints","packed_prefix_checks","packed_lookup_calls","packed_lookup_bytes","packed_lookup_ints","packed_materializations","repair_expansions","repair_open_bytes","repair_open_ints","repair_prefix_checks","repair_materializations","repair_read_bytes","repair_read_ints","repair_suffix_slot_tests","repair_clean_anchors","repair_dirty_anchors","repair_clean_records","repair_stale_records","repair_seed_validation_checks","repair_cold_scope"];
 const roots=Array.from({length:16},(_,i)=>M.makeRoot(38022100+i)),rows=[];
 let audit={roots:roots.length,trajectories:0,epochs:0,exact_classifications:0,field_checks:0,payload_checks:0,live_epochs:0};
 for(let cap of [32,64,128,1024])for(let arm of ["transport","scoped","universal"]){
  let sums={expanded:{},packed:{},repair:{},repair_bigint:{}};
  for(let root of roots){
   let states=[init(),init(),init(),init()];audit.trajectories++;
   for(let epoch of root.epochs){
    let action=arm==="transport"?states[0].payload===null?"U":"T":arm==="scoped"?"S":"U",live=root.seed%4===0;
    const configs=[{}, {packed:true}, {packed:true,packedRepair:true}, {packed:true,packedRepair:true,numberPath:false}];
    let os=configs.map((o,i)=>M.execute(root,epoch,states[i],action,"binary",cap,{...o,live}));
    let x=os[0];
    for(let q of os.slice(1)){
     for(let k of fields){ck(q.work[k]===x.work[k],"reference field mismatch "+k);audit.field_checks++}
     ck(same(x.next.payload,q.next.payload)&&x.next.lastFallback===q.next.lastFallback,"next-state parity");audit.payload_checks++;
    }
    for(let [i,q] of os.entries()){
     ck(q.work.correct===q.work.requests&&q.work.cache_bytes<=cap,"exact and cap");
     if(i>=2)ck(q.work.decoded_records===0&&q.work.repair_expansions===0&&q.work.packed_materializations===0,"full expansion");
    }
    audit.epochs++;audit.exact_classifications+=4*x.work.correct;if(live)audit.live_epochs++;
    for(let [i,label] of ["expanded","packed","repair","repair_bigint"].entries())for(let k of fields.concat(extra)){
     let q=os[i].work;if(k==="cache_bytes"||k==="peak_candidate_bytes")sums[label][k]=Math.max(sums[label][k]??0,q[k]??0);
     else sums[label][k]=(sums[label][k]??0)+(q[k]??0)
    }
    states=os.map(o=>o.next)
   }
  }
  rows.push({cap,arm,...sums});
 }
 return {scope:"fresh public policy trajectories, matched exact logical work and encoded bytes; packed repair versus prior expanded repair",audit,rows}
};
console.log(JSON.stringify(repairPolicy380(fastEnvelope380(),sliceBisection380(),frontierControl380,witnessCodec380(),packedFrontier380(),packedRepair380,compactControl380),null,2));
